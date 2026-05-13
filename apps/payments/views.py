"""
Payment views — initiate, return, webhook, and a small test sandbox.
"""
from __future__ import annotations

import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from apps.orders.models import Order

from .gateways import GatewayConfigurationError, get_gateway
from .gateways.base import GatewaySignatureError
from .models import Payment
from .services import apply_verification

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ #
#  1. INITIATE — buyer comes here from the checkout step 2 form.
# ------------------------------------------------------------------ #

class InitiatePaymentView(LoginRequiredMixin, View):
    template_name = 'payments/initiate.html'

    def post(self, request, order_number):
        order = get_object_or_404(
            Order, order_number=order_number, buyer=request.user
        )

        if order.status not in (Order.Status.PENDING, Order.Status.AWAITING_PAYMENT):
            messages.info(request, f'This order is already {order.get_status_display()}.')
            return redirect('orders:confirmation', order_number=order.order_number)

        gateway_code = (
            request.POST.get('gateway')
            or order.payment_method
            or 'jazzcash'
        )

        try:
            gateway = get_gateway(gateway_code)
        except GatewayConfigurationError as exc:
            messages.error(request, f'Selected payment method is unavailable: {exc}')
            return redirect('orders:checkout')

        # Mark the order's chosen method (in case the user picked a
        # different one on this attempt).
        if order.payment_method != gateway.code and gateway.code != 'test':
            order.payment_method = gateway.code
            order.save(update_fields=['payment_method', 'updated_at'])

        from django.conf import settings
        is_test = bool(getattr(settings, 'PAYMENTS_TEST_MODE', True))

        payment = Payment.objects.create(
            order=order,
            gateway=gateway.code if not is_test else _real_code_for_method(order.payment_method),
            amount=order.total_amount,
            is_test=is_test,
        )

        try:
            result = gateway.initiate(payment, request)
        except GatewayConfigurationError as exc:
            payment.status = Payment.Status.FAILED
            payment.error_message = str(exc)[:255]
            payment.save(update_fields=['status', 'error_message', 'updated_at'])
            messages.error(request, f'Could not start payment: {exc}')
            return redirect('orders:checkout')

        payment.initiate_payload = {'kind': result.kind, 'extra': result.raw}
        payment.status = Payment.Status.PENDING
        payment.save(update_fields=['initiate_payload', 'status', 'updated_at'])

        # Mark the order as awaiting payment if it isn't already
        if order.status == Order.Status.PENDING:
            order.status = Order.Status.AWAITING_PAYMENT
            order.save(update_fields=['status', 'updated_at'])

        if result.kind == 'redirect':
            return redirect(result.redirect_url)

        # form_post — render an auto-submit page that POSTs to the gateway.
        return render(request, self.template_name, {
            'order':       order,
            'payment':     payment,
            'form_url':    result.form_url,
            'form_fields': result.form_fields,
            'gateway':     gateway,
        })


def _real_code_for_method(method: str) -> str:
    """Map an Order.PaymentMethod value to a Payment.Gateway value."""
    return {
        'jazzcash':  Payment.Gateway.JAZZCASH,
        'easypaisa': Payment.Gateway.EASYPAISA,
        'card':      Payment.Gateway.SAFEPAY,
    }.get(method, Payment.Gateway.TEST)


# ------------------------------------------------------------------ #
#  2. RETURN — user-facing redirect target after the gateway flow.
# ------------------------------------------------------------------ #

@method_decorator(csrf_exempt, name='dispatch')
class PaymentReturnView(View):
    """Shared return endpoint for every gateway. Decoded by gateway code."""

    def get(self, request, gateway_code):
        return self._handle(request, gateway_code)

    def post(self, request, gateway_code):
        return self._handle(request, gateway_code)

    def _handle(self, request, gateway_code):
        try:
            gateway = get_gateway(gateway_code)
        except GatewayConfigurationError:
            return HttpResponseBadRequest('Unknown gateway.')

        try:
            result = gateway.verify_callback(request)
        except GatewaySignatureError:
            logger.warning('Bad signature on payment return for %s', gateway_code)
            return HttpResponseBadRequest('Invalid signature.')

        payment = (
            Payment.objects
            .select_related('order', 'order__buyer')
            .filter(transaction_ref=result.transaction_ref)
            .first()
        )
        if payment is None:
            return HttpResponseBadRequest('Unknown transaction reference.')

        apply_verification(payment, result, source='callback')

        if payment.is_successful:
            messages.success(request, 'Payment received. Thank you!')
            return redirect('orders:confirmation', order_number=payment.order.order_number)

        if result.status == 'pending':
            messages.info(request, 'Payment is being confirmed. Please wait a moment.')
            return redirect('orders:confirmation', order_number=payment.order.order_number)

        messages.error(
            request,
            f'Payment did not complete: {result.error_message or "Please try again."}',
        )
        return redirect('orders:checkout')


# ------------------------------------------------------------------ #
#  3. WEBHOOK — server-to-server (Safepay) IPN endpoint.
# ------------------------------------------------------------------ #

@method_decorator(csrf_exempt, name='dispatch')
class PaymentWebhookView(View):

    def post(self, request, gateway_code):
        try:
            gateway = get_gateway(gateway_code)
        except GatewayConfigurationError:
            return HttpResponseBadRequest('Unknown gateway.')

        try:
            result = gateway.verify_webhook(request)
        except GatewaySignatureError:
            logger.warning('Webhook signature failed for %s', gateway_code)
            return HttpResponseBadRequest('Invalid signature.')

        payment = (
            Payment.objects
            .select_related('order', 'order__buyer')
            .filter(transaction_ref=result.transaction_ref)
            .first()
        )
        if payment is None:
            # Always 200 to a webhook to prevent retries of unknown refs.
            return HttpResponse('Unknown transaction', status=200)

        apply_verification(payment, result, source='webhook')
        return HttpResponse('OK', status=200)


# ------------------------------------------------------------------ #
#  4. TEST SANDBOX — fake gateway page used in PAYMENTS_TEST_MODE.
# ------------------------------------------------------------------ #

class TestCheckoutView(View):
    """A tiny page that lets the buyer click 'Pay' or 'Decline' on the test gateway."""
    template_name = 'payments/test_checkout.html'

    def get(self, request, transaction_ref):
        payment = get_object_or_404(Payment, transaction_ref=transaction_ref)
        return render(request, self.template_name, {'payment': payment})

    def post(self, request, transaction_ref):
        payment = get_object_or_404(Payment, transaction_ref=transaction_ref)
        outcome = request.POST.get('outcome', 'success')
        return_url = (
            reverse('payments:return', kwargs={'gateway_code': 'test'})
            + f'?tx={payment.transaction_ref}&outcome={outcome}'
        )
        return redirect(return_url)
