from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count


class ReviewQuerySet(models.QuerySet):
    def for_product(self, product):
        return self.filter(product=product).select_related('buyer')

    def aggregate_for_product(self, product):
        """Returns ``{'avg': Decimal|None, 'count': int}`` for the product."""
        agg = self.filter(product=product).aggregate(
            avg=Avg('rating'), count=Count('id')
        )
        return {'avg': agg['avg'], 'count': agg['count'] or 0}


class Review(models.Model):
    """
    A buyer's review of a product they have purchased and received.

    Eligibility (enforced in the form/view, not the DB) requires at
    least one OrderItem for this (buyer, product) pair belonging to an
    Order with ``status == 'delivered'``. One review per (buyer, product).
    """

    RATING_CHOICES = [(i, f'{i} star{"s" if i != 1 else ""}') for i in range(1, 6)]

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='reviews',
    )

    rating = models.PositiveSmallIntegerField(
        choices=RATING_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    title  = models.CharField(max_length=120)
    body   = models.TextField(max_length=2000)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ReviewQuerySet.as_manager()

    class Meta:
        unique_together = ('buyer', 'product')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['product', '-created_at']),
            models.Index(fields=['buyer', '-created_at']),
        ]
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'

    def __str__(self):
        return f'{self.buyer.email} → {self.product.title} ({self.rating}★)'


# ------------------------------------------------------------------ #
#  Eligibility helper (single source of truth)
# ------------------------------------------------------------------ #

def buyer_can_review(buyer, product):
    """
    Returns True if ``buyer`` has at least one delivered order item for
    ``product``. Imported lazily by views/forms to avoid pulling in the
    orders app at import time.
    """
    if not (buyer and buyer.is_authenticated and getattr(buyer, 'is_buyer', False)):
        return False

    from apps.orders.models import Order, OrderItem

    return OrderItem.objects.filter(
        order__buyer=buyer,
        order__status=Order.Status.DELIVERED,
        product=product,
    ).exists()
