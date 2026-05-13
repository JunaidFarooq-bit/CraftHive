"""
TestGateway — used in development / staging when PAYMENTS_TEST_MODE=True.

It hosts a tiny "fake gateway" page (rendered by the payments app
itself) where the buyer can click "Pay" or "Decline". Both buttons
post back to our return URL with a deterministic, signature-free
result so the rest of the flow can be exercised end-to-end without
real merchant credentials.
"""
from __future__ import annotations

from django.http import HttpRequest
from django.urls import reverse

from .base import InitiationResult, PaymentGateway, VerificationResult


class TestGateway(PaymentGateway):
    code = 'test'
    display_name = 'Test Sandbox'

    def initiate(self, payment, request: HttpRequest) -> InitiationResult:
        url = request.build_absolute_uri(
            reverse('payments:test_checkout', kwargs={'transaction_ref': payment.transaction_ref})
        )
        return InitiationResult(kind='redirect', redirect_url=url, raw={'mode': 'test'})

    def verify_callback(self, request: HttpRequest) -> VerificationResult:
        outcome = (request.GET.get('outcome') or request.POST.get('outcome') or '').lower()
        tx = request.GET.get('tx') or request.POST.get('tx', '')
        if outcome == 'success':
            return VerificationResult(status='success', transaction_ref=tx,
                                      gateway_ref=f'TEST-{tx}', raw={'outcome': outcome})
        if outcome == 'cancelled':
            return VerificationResult(status='cancelled', transaction_ref=tx,
                                      error_message='Buyer cancelled at sandbox',
                                      raw={'outcome': outcome})
        return VerificationResult(status='failed', transaction_ref=tx,
                                  error_message='Sandbox declined the payment',
                                  raw={'outcome': outcome})

    def verify_webhook(self, request: HttpRequest) -> VerificationResult:
        # The test gateway treats the callback as authoritative.
        return self.verify_callback(request)
