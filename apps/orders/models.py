import uuid
from django.db import models
from django.urls import reverse


def generate_order_number():
    """Generates CH-XXXXXXXX style order number."""
    uid = uuid.uuid4().hex[:8].upper()
    return f'CH-{uid}'


class Order(models.Model):

    class Status(models.TextChoices):
        PENDING            = 'pending',            'Pending'
        AWAITING_PAYMENT   = 'awaiting_payment',   'Awaiting Payment'
        PAYMENT_VERIFIED   = 'payment_verified',   'Payment Verified'
        PROCESSING         = 'processing',          'Processing'
        SHIPPED            = 'shipped',             'Shipped'
        DELIVERED          = 'delivered',           'Delivered'
        CANCELLED          = 'cancelled',           'Cancelled'

    class PaymentMethod(models.TextChoices):
        JAZZCASH      = 'jazzcash',      'JazzCash'
        EASYPAISA     = 'easypaisa',     'EasyPaisa'
        CARD          = 'card',          'Debit / Credit Card'
        # Legacy value kept for historical orders only — never offered in the UI.
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer (legacy)'

    buyer = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.PROTECT,      # never delete a user with orders
        related_name='orders',
    )

    order_number = models.CharField(
        max_length=20,
        unique=True,
        default=generate_order_number,
        editable=False,
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
    )
    payment_proof = models.FileField(
        upload_to='payment_proofs/%Y/%m/',
        null=True, blank=True,
    )
    payment_verified_at = models.DateTimeField(null=True, blank=True)

    # Shipping snapshot (stored on order, not FK — address can change)
    shipping_name    = models.CharField(max_length=150)
    shipping_phone   = models.CharField(max_length=13)
    shipping_address = models.TextField()
    shipping_city    = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['buyer', 'status']),
            models.Index(fields=['order_number']),
        ]
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'

    def __str__(self):
        return f'{self.order_number} — {self.buyer.email}'

    def get_absolute_url(self):
        return reverse('orders:confirmation', kwargs={'order_number': self.order_number})

    @property
    def item_count(self):
        return self.items.count()


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,    # preserve history even if product is soft-deleted
        related_name='order_items',
    )
    quantity   = models.PositiveIntegerField()
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text='Snapshot of price at time of purchase — never changes.',
    )

    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'

    def __str__(self):
        return f'{self.quantity}x {self.product.title} ({self.order.order_number})'

    @property
    def subtotal(self):
        return self.quantity * self.unit_price