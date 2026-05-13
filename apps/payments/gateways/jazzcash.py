"""
JazzCash Hosted Checkout adapter.

Reference (public docs): JazzCash "Page Redirection (HTTP Post)" flow.
  1. We POST a form (with a signed ``pp_SecureHash``) to JazzCash's
     ``CustomerPortal/transactionmanagement/merchantform/`` endpoint.
  2. The buyer authenticates on JazzCash and is redirected back to
     our ``ReturnURL`` with the same fields plus ``pp_ResponseCode``.
  3. We re-compute the hash on the return payload and verify it.

Signature algorithm
-------------------
    sorted_keys = [k for k, v in payload.items() if v not in ('', None) and k != 'pp_SecureHash']
    sorted_keys.sort()
    raw = INTEGRITY_SALT + '&' + '&'.join(payload[k] for k in sorted_keys)
    pp_SecureHash = HMAC-SHA256(INTEGRITY_SALT, raw).hexdigest().upper()

Required env (production):
    JAZZCASH_MERCHANT_ID
    JAZZCASH_PASSWORD
    JAZZCASH_INTEGRITY_SALT
    JAZZCASH_BASE_URL    (defaults to sandbox)
"""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta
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


# ------------------------------------------------------------------ #
#  Public helper — exposed so tests can call it without a live request
# ------------------------------------------------------------------ #

def compute_secure_hash(payload: dict, integrity_salt: str) -> str:
    """
    Compute JazzCash's ``pp_SecureHash`` for the given payload.

    Implementation follows the official spec exactly: keys are filtered
    (drop empty values + drop ``pp_SecureHash`` itself), sorted
    alphabetically, the *values* are joined with ``&`` and prefixed by
    the integrity salt + ``&``. The HMAC-SHA256 is keyed by the salt.
    """
    items = sorted(
        (k, str(v)) for k, v in payload.items()
        if v not in ('', None) and k != 'pp_SecureHash'
    )
    raw = integrity_salt + '&' + '&'.join(v for _, v in items)
    digest = hmac.new(integrity_salt.encode('utf-8'),
                      raw.encode('utf-8'),
                      hashlib.sha256).hexdigest()
    return digest.upper()


class JazzCashGateway(PaymentGateway):
    code = 'jazzcash'
    display_name = 'JazzCash'

    DEFAULT_BASE = (
        'https://sandbox.jazzcash.com.pk/'
        'CustomerPortal/transactionmanagement/merchantform/'
    )

    def __init__(self):
        self.merchant_id    = getattr(settings, 'JAZZCASH_MERCHANT_ID', '')
        self.password       = getattr(settings, 'JAZZCASH_PASSWORD', '')
        self.integrity_salt = getattr(settings, 'JAZZCASH_INTEGRITY_SALT', '')
        self.base_url       = getattr(settings, 'JAZZCASH_BASE_URL', self.DEFAULT_BASE)

        if not all([self.merchant_id, self.password, self.integrity_salt]):
            raise GatewayConfigurationError(
                'JazzCash credentials are not configured. Set '
                'JAZZCASH_MERCHANT_ID, JAZZCASH_PASSWORD and JAZZCASH_INTEGRITY_SALT.'
            )

    # ------------------------------------------------------------------ #
    #  Initiate
    # ------------------------------------------------------------------ #

    def initiate(self, payment, request: HttpRequest) -> InitiationResult:
        now = datetime.utcnow()
        expiry = now + timedelta(hours=1)

        # JazzCash works in paisa (smallest unit) and dates as YYYYMMDDHHMMSS.
        amount_paisa = int(Decimal(payment.amount) * 100)

        return_url = request.build_absolute_uri(
            reverse('payments:return', kwargs={'gateway_code': self.code})
        )

        payload: dict[str, str] = {
            'pp_Version':         '1.1',
            'pp_TxnType':         'MWALLET',
            'pp_Language':        'EN',
            'pp_MerchantID':      self.merchant_id,
            'pp_SubMerchantID':   '',
            'pp_Password':        self.password,
            'pp_BankID':          '',
            'pp_ProductID':       '',
            'pp_TxnRefNo':        payment.transaction_ref,
            'pp_Amount':          str(amount_paisa),
            'pp_TxnCurrency':     'PKR',
            'pp_TxnDateTime':     now.strftime('%Y%m%d%H%M%S'),
            'pp_BillReference':   payment.order.order_number,
            'pp_Description':     f'CraftHive order {payment.order.order_number}',
            'pp_TxnExpiryDateTime': expiry.strftime('%Y%m%d%H%M%S'),
            'pp_ReturnURL':       return_url,
            'ppmpf_1': '', 'ppmpf_2': '', 'ppmpf_3': '', 'ppmpf_4': '', 'ppmpf_5': '',
        }
        payload['pp_SecureHash'] = compute_secure_hash(payload, self.integrity_salt)

        return InitiationResult(
            kind='form_post',
            form_url=self.base_url,
            form_fields=payload,
            raw={'amount_paisa': amount_paisa},
        )

    # ------------------------------------------------------------------ #
    #  Verify (callback + webhook share the same payload format)
    # ------------------------------------------------------------------ #

    def _verify(self, data: dict) -> VerificationResult:
        received_hash = (data.get('pp_SecureHash') or '').upper()
        expected_hash = compute_secure_hash(data, self.integrity_salt)
        signature_ok  = hmac.compare_digest(received_hash, expected_hash)

        response_code = data.get('pp_ResponseCode', '')
        tx = data.get('pp_TxnRefNo', '')

        if not signature_ok:
            return VerificationResult(
                status='failed', transaction_ref=tx,
                error_code='SIGNATURE_INVALID',
                error_message='JazzCash response signature did not validate.',
                raw=data,
            )

        # Per JazzCash docs: "000" == success.
        if response_code == '000':
            return VerificationResult(
                status='success', transaction_ref=tx,
                gateway_ref=data.get('pp_RetreivalReferenceNo', '') or data.get('pp_AuthCode', ''),
                raw=data,
            )

        return VerificationResult(
            status='failed', transaction_ref=tx,
            error_code=response_code,
            error_message=data.get('pp_ResponseMessage', 'JazzCash declined the payment.'),
            raw=data,
        )

    def verify_callback(self, request: HttpRequest) -> VerificationResult:
        data = request.POST.dict() if request.method == 'POST' else request.GET.dict()
        return self._verify(data)

    def verify_webhook(self, request: HttpRequest) -> VerificationResult:
        # JazzCash uses the same return-URL semantics for IPN.
        return self.verify_callback(request)
