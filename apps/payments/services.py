"""
Stateful operations on a Payment row, used by both the user-facing
return view and the webhook view. Keeping them here means we have
exactly one place that flips the order to PAYMENT_VERIFIED, ensuring
idempotency and consistent emails.
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order

from .models import Payment


@transaction.atomic
def apply_verification(payment: Payment, result, *, source: str) -> None:
    """
    Apply a ``VerificationResult`` to a Payment row and the linked Order.

    ``source`` is either ``'callback'`` or ``'webhook'`` — purely for
    the audit trail in ``last_response``.

    Idempotent: a Payment already in a terminal state is never re-flipped.
    """
    payment = (
        Payment.objects.select_for_update()
        .select_related('order')
        .get(pk=payment.pk)
    )

    if payment.is_terminal:
        # Most likely the webhook arrived after the callback already
        # finalized things. That is normal — do nothing.
        return

    payment.attempts = (payment.attempts or 0) + 1
    payment.last_response = {'source': source, **(result.raw or {})}
    if result.gateway_ref:
        payment.gateway_ref = result.gateway_ref

    if result.status == 'success':
        payment.status = Payment.Status.SUCCESS
        payment.completed_at = timezone.now()
        payment.error_code = ''
        payment.error_message = ''
        payment.save(update_fields=[
            'status', 'attempts', 'last_response', 'gateway_ref',
            'completed_at', 'error_code', 'error_message', 'updated_at',
        ])

        # Promote the order — only if it isn't already past this point.
        order = payment.order
        if order.status in (Order.Status.PENDING, Order.Status.AWAITING_PAYMENT):
            order.status = Order.Status.PAYMENT_VERIFIED
            order.payment_verified_at = timezone.now()
            order.save(update_fields=['status', 'payment_verified_at', 'updated_at'])
        return

    if result.status == 'cancelled':
        payment.status = Payment.Status.CANCELLED
    else:
        payment.status = Payment.Status.FAILED

    payment.error_code    = (result.error_code or '')[:64]
    payment.error_message = (result.error_message or '')[:255]
    payment.save(update_fields=[
        'status', 'attempts', 'last_response', 'gateway_ref',
        'error_code', 'error_message', 'updated_at',
    ])
