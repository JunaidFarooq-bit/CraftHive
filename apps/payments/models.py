"""
Payment record — the canonical source of truth for a single payment
attempt against an Order. Multiple Payments can exist per Order if the
buyer retries after a failure; only one can be in SUCCESS state at any
time, enforced at the application layer.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

from django.db import models


def generate_transaction_ref() -> str:
    """Returns ``T-XXXXXXXXXXXX`` (12 hex chars). Sent to the gateway as our reference."""
    return f'T-{uuid.uuid4().hex[:12].upper()}'


class Payment(models.Model):

    class Status(models.TextChoices):
        INITIATED = 'initiated', 'Initiated'   # row created, before redirect
        PENDING   = 'pending',   'Pending'     # redirected to gateway, awaiting result
        SUCCESS   = 'success',   'Success'
        FAILED    = 'failed',    'Failed'
        CANCELLED = 'cancelled', 'Cancelled'   # buyer aborted at gateway
        REFUNDED  = 'refunded',  'Refunded'

    class Gateway(models.TextChoices):
        JAZZCASH  = 'jazzcash',  'JazzCash'
        EASYPAISA = 'easypaisa', 'EasyPaisa'
        SAFEPAY   = 'safepay',   'Card (Safepay)'
        TEST      = 'test',      'Test (sandbox)'

    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.PROTECT,
        related_name='payments',
    )
    gateway = models.CharField(max_length=20, choices=Gateway.choices)
    status  = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.INITIATED,
        db_index=True,
    )

    transaction_ref = models.CharField(
        max_length=32,
        unique=True,
        default=generate_transaction_ref,
        editable=False,
        help_text='Our reference, sent to the gateway.',
    )
    gateway_ref = models.CharField(
        max_length=128,
        blank=True,
        help_text='The gateway-side identifier (e.g. RetrievalReferenceNo, TransactionId).',
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)

    # Snapshots of provider payload — JSON-encoded text so we never lose context.
    initiate_payload = models.JSONField(default=dict, blank=True)
    last_response    = models.JSONField(default=dict, blank=True)

    error_code    = models.CharField(max_length=64, blank=True)
    error_message = models.CharField(max_length=255, blank=True)

    attempts = models.PositiveIntegerField(default=0)
    is_test  = models.BooleanField(default=False, help_text='True when created in PAYMENTS_TEST_MODE.')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order', 'status']),
            models.Index(fields=['gateway', 'status']),
            models.Index(fields=['transaction_ref']),
        ]
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'

    def __str__(self):
        return f'{self.transaction_ref} ({self.gateway}/{self.status})'

    # ------------------------------------------------------------------ #
    #  Status helpers
    # ------------------------------------------------------------------ #

    @property
    def is_terminal(self) -> bool:
        return self.status in {
            self.Status.SUCCESS, self.Status.FAILED,
            self.Status.CANCELLED, self.Status.REFUNDED,
        }

    @property
    def is_successful(self) -> bool:
        return self.status == self.Status.SUCCESS
