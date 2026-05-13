from django.conf import settings
from django.db import models


class WishlistItem(models.Model):
    """
    A single saved product for one user. There is no parent ``Wishlist``
    object — the set of WishlistItems for a user *is* their wishlist.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wishlist_items',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='wishlisted_by',
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-added_at']
        indexes = [
            models.Index(fields=['user', '-added_at']),
        ]
        verbose_name = 'Wishlist item'
        verbose_name_plural = 'Wishlist items'

    def __str__(self):
        return f'{self.user.email} ♥ {self.product.title}'
