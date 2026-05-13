"""
EasyPaisa Hosted Checkout adapter (a.k.a. "Easypay").

Reference (public docs): Telenor Microfinance Bank — Easypay
"Hosted Checkout Initiate Request". The merchant POSTs an HTML form
to the Easypay endpoint with parameters and an HMAC-SHA256
``hashRequest`` signature; Easypay then displays the buyer-facing
checkout page (which lets the buyer pay via Mobile Account, OTC, or
card on file).

Signature algorithm
-------------------
Easypay sorts the **non-hash** parameters by key, joins each as
``key=value`` with ``&`` separators, and signs that string with the
merchant's hash key::

    raw = '&'.join(f'{k}={v}' for k, v in sorted(params.items()))
    hashRequest = HMAC-SHA256(hash_key, raw).hexdigest().upper()

The same scheme verifies the response payload (Easypay sends back a
``hashRequest`` in the redirect URL).

Required env (production):
    EASYPAISA_STORE_ID
    EASYPAISA_HASH_KEY
    EASYPAISA_BASE_URL    (defaults to sandbox)
"""
from __future__ import annotations

import hashlib
import hmac
from decimal import Decimal

from django.conf import settings
from django.http import HttpRequest
from django.urls import reverse

from .base import (
    GatewayConfigurationError,
    InitiationResult,
    PaymentGateway,
    VerificationResult,
)


def compute_easypaisa_hash(payload: dict, hash_key: str) -> str:
    items = sorted(
        (k, str(v)) for k, v in payload.items()
        if v not in ('', None) and k != 'hashRequest'
    )
    raw = '&'.join(f'{k}={v}' for k, v in items)
    digest = hmac.new(hash_key.encode('utf-8'),
                      raw.encode('utf-8'),
                      hashlib.sha256).hexdigest()
    return digest.upper()


class EasyPaisaGateway(PaymentGateway):
    code = 'easypaisa'
    display_name = 'EasyPaisa'

    DEFAULT_BASE = 'https://easypay.easypaisa.com.pk/easypay/Index.jsf'

    def __init__(self):
        self.store_id = getattr(settings, 'EASYPAISA_STORE_ID', '')
        self.hash_key = getattr(settings, 'EASYPAISA_HASH_KEY', '')
        self.base_url = getattr(settings, 'EASYPAISA_BASE_URL', self.DEFAULT_BASE)

        if not all([self.store_id, self.hash_key]):
            raise GatewayConfigurationError(
                'EasyPaisa credentials are not configured. Set '
                'EASYPAISA_STORE_ID and EASYPAISA_HASH_KEY.'
            )

    def initiate(self, payment, request: HttpRequest) -> InitiationResult:
        post_url = request.build_absolute_uri(
            reverse('payments:return', kwargs={'gateway_code': self.code})
        )

        payload: dict[str, str] = {
            'storeId':         self.store_id,
            'amount':          f'{Decimal(payment.amount):.2f}',
            'orderRefNum':     payment.transaction_ref,
            'paymentMethod':   'CC_PAYMENT_METHOD',  # supports cards + wallet picker
            'postBackURL':     post_url,
            'mobileAccountNo': '',
            'emailAddr':       payment.order.buyer.email,
        }
        payload['hashRequest'] = compute_easypaisa_hash(payload, self.hash_key)

        return InitiationResult(kind='form_post', form_url=self.base_url, form_fields=payload)

    def _verify(self, data: dict) -> VerificationResult:
        received = (data.get('hashRequest') or '').upper()
        expected = compute_easypaisa_hash(data, self.hash_key)
        if not hmac.compare_digest(received, expected):
            return VerificationResult(
                status='failed',
                transaction_ref=data.get('orderRefNum', ''),
                error_code='SIGNATURE_INVALID',
                error_message='EasyPaisa response signature did not validate.',
                raw=data,
            )

        # Easypay returns ``status=SUCCESS`` (or ``responseCode=0000``) on success.
        status_str    = (data.get('status') or '').upper()
        response_code = data.get('responseCode', '')
        if status_str == 'SUCCESS' or response_code == '0000':
            return VerificationResult(
                status='success',
                transaction_ref=data.get('orderRefNum', ''),
                gateway_ref=data.get('paymentToken', '') or data.get('transactionId', ''),
                raw=data,
            )
        if status_str in ('CANCEL', 'CANCELLED'):
            return VerificationResult(
                status='cancelled',
                transaction_ref=data.get('orderRefNum', ''),
                error_message='Buyer cancelled at EasyPaisa.',
                raw=data,
            )
        return VerificationResult(
            status='failed',
            transaction_ref=data.get('orderRefNum', ''),
            error_code=response_code,
            error_message=data.get('responseDesc') or 'EasyPaisa declined the payment.',
            raw=data,
        )

    def verify_callback(self, request: HttpRequest) -> VerificationResult:
        data = request.POST.dict() if request.method == 'POST' else request.GET.dict()
        return self._verify(data)

    def verify_webhook(self, request: HttpRequest) -> VerificationResult:
        return self.verify_callback(request)
