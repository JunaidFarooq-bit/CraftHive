"""
Safepay V2 adapter (Pakistani card aggregator).

Reference: https://docs.getsafepay.com — V2 ``order/init`` flow.

  1. Server-to-server POST to ``/order/v1/init`` with ``Authorization:
     Bearer <api_secret>``. Returns a ``tracker.token``.
  2. Redirect the buyer to ``{base}/embedded/checkout`` with that token.
  3. After payment, Safepay redirects the buyer to our return URL
     including ``?tracker=...&order_id=...&state=TRACKER_ENDED``.
  4. The webhook is the authoritative result. Body is JSON, signed
     with HMAC-SHA256 of the raw body using ``SAFEPAY_WEBHOOK_SECRET``
     and delivered in the ``X-SFPY-SIGNATURE`` header.

Required env (production):
    SAFEPAY_API_KEY
    SAFEPAY_API_SECRET
    SAFEPAY_WEBHOOK_SECRET
    SAFEPAY_BASE_URL    (defaults to sandbox)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
from decimal import Decimal

import requests
from django.conf import settings
from django.http import HttpRequest
from django.urls import reverse

from .base import (
    GatewayConfigurationError,
    GatewaySignatureError,
    InitiationResult,
    PaymentGateway,
    VerificationResult,
)

logger = logging.getLogger(__name__)


class SafepayGateway(PaymentGateway):
    code = 'safepay'
    display_name = 'Card (Safepay)'

    DEFAULT_BASE = 'https://sandbox.api.getsafepay.com'

    def __init__(self):
        self.api_key        = getattr(settings, 'SAFEPAY_API_KEY', '')
        self.api_secret     = getattr(settings, 'SAFEPAY_API_SECRET', '')
        self.webhook_secret = getattr(settings, 'SAFEPAY_WEBHOOK_SECRET', '')
        self.base_url       = getattr(settings, 'SAFEPAY_BASE_URL', self.DEFAULT_BASE).rstrip('/')

        if not all([self.api_key, self.api_secret, self.webhook_secret]):
            raise GatewayConfigurationError(
                'Safepay credentials are not configured. Set '
                'SAFEPAY_API_KEY, SAFEPAY_API_SECRET and SAFEPAY_WEBHOOK_SECRET.'
            )

    # ------------------------------------------------------------------ #
    #  Initiate (REST)
    # ------------------------------------------------------------------ #

    def initiate(self, payment, request: HttpRequest) -> InitiationResult:
        return_url = request.build_absolute_uri(
            reverse('payments:return', kwargs={'gateway_code': self.code})
        )
        body = {
            'client': self.api_key,
            'amount': int(Decimal(payment.amount) * 100),  # paisa
            'currency': 'PKR',
            'environment': 'sandbox' if 'sandbox' in self.base_url else 'production',
            'order_id': payment.transaction_ref,
            'redirect_url': return_url,
            'cancel_url': return_url + '?safepay_cancel=1',
            'metadata': {
                'order_number': payment.order.order_number,
                'buyer_email':  payment.order.buyer.email,
            },
        }
        try:
            r = requests.post(
                f'{self.base_url}/order/v1/init',
                json=body,
                headers={
                    'Authorization': f'Bearer {self.api_secret}',
                    'Content-Type':  'application/json',
                },
                timeout=15,
            )
            r.raise_for_status()
        except requests.RequestException as exc:
            logger.exception('Safepay init failed')
            raise GatewayConfigurationError(f'Safepay init failed: {exc}') from exc

        data = r.json()
        token = (data.get('data') or {}).get('tracker', {}).get('token') or data.get('token', '')
        if not token:
            raise GatewayConfigurationError(f'Safepay init returned no tracker token: {data}')

        checkout_url = (
            f'{self.base_url.replace("api.", "")}/embedded/checkout/'
            f'?env=sandbox&beacon={token}&source=custom'
        )
        return InitiationResult(
            kind='redirect',
            redirect_url=checkout_url,
            raw={'tracker_token': token, 'init_response': data},
        )

    # ------------------------------------------------------------------ #
    #  Verify
    # ------------------------------------------------------------------ #

    def verify_callback(self, request: HttpRequest) -> VerificationResult:
        # The user-facing callback only carries query params we can't fully trust;
        # we record them, then defer to the webhook for authoritative status.
        cancelled = request.GET.get('safepay_cancel') == '1'
        state = request.GET.get('state', '')
        order_id = request.GET.get('order_id') or request.GET.get('orderId') or ''

        if cancelled or state == 'TRACKER_CANCELLED':
            return VerificationResult(
                status='cancelled', transaction_ref=order_id,
                error_message='Buyer cancelled at Safepay.', raw=request.GET.dict(),
            )

        # Default: mark pending — the webhook will flip to success/failed.
        return VerificationResult(
            status='pending', transaction_ref=order_id,
            raw=request.GET.dict(),
        )

    def verify_webhook(self, request: HttpRequest) -> VerificationResult:
        body = request.body or b''
        signature = request.headers.get('X-SFPY-SIGNATURE', '')
        expected  = hmac.new(self.webhook_secret.encode('utf-8'),
                             body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature.lower(), expected.lower()):
            raise GatewaySignatureError('Safepay webhook signature mismatch.')

        try:
            payload = json.loads(body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GatewaySignatureError(f'Invalid JSON in Safepay webhook: {exc}') from exc

        data       = payload.get('data') or payload
        order_id   = (data.get('order') or {}).get('order_id') or data.get('order_id', '')
        gw_ref     = (data.get('tracker') or {}).get('token') or data.get('tracker_id', '')
        status_str = (data.get('state') or data.get('status') or '').upper()

        if status_str in ('TRACKER_ENDED', 'COMPLETED', 'PAID', 'TRACKER_PAID'):
            return VerificationResult(
                status='success', transaction_ref=order_id,
                gateway_ref=gw_ref, raw=payload,
            )
        if status_str in ('TRACKER_CANCELLED', 'CANCELLED'):
            return VerificationResult(
                status='cancelled', transaction_ref=order_id,
                error_message='Buyer cancelled.', raw=payload,
            )
        return VerificationResult(
            status='failed', transaction_ref=order_id,
            error_code=status_str,
            error_message=data.get('reason') or 'Safepay declined the payment.',
            raw=payload,
        )
