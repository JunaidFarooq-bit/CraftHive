"""
Signal handlers that fire transactional emails.

Design notes
------------
* Order.status changes are detected via ``post_save`` + a small
  ``pre_save`` cache to compare the previous DB value, which keeps the
  logic in one place without overriding ``Order.save()``.
* Artisan verification fires when ``is_verified`` flips from False→True.
* Payment success/failure emails are dispatched from
  ``apps.payments.signals`` (kept there because they need access to the
  Payment model). This module only handles Order + ArtisanProfile.
"""
from __future__ import annotations

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.artisans.models import ArtisanProfile
from apps.orders.models import Order

from .emails import artisan_emails_for_order, send_templated_mail


# ------------------------------------------------------------------ #
#  Order: track status transitions
# ------------------------------------------------------------------ #

@receiver(pre_save, sender=Order)
def _cache_old_status(sender, instance, **kwargs):
    """Stash the previous status on the in-memory instance so post_save can compare."""
    if not instance.pk:
        instance._old_status = None
        return
    try:
        instance._old_status = Order.objects.only('status').get(pk=instance.pk).status
    except Order.DoesNotExist:
        instance._old_status = None


@receiver(post_save, sender=Order)
def _order_post_save(sender, instance, created, **kwargs):
    if created:
        # Notify buyer
        send_templated_mail(
            'order_placed',
            f'Order placed — {instance.order_number}',
            [instance.buyer.email],
            {'order': instance, 'recipient': 'buyer'},
        )
        # Notify each artisan whose products are in the order
        for email in artisan_emails_for_order(instance):
            send_templated_mail(
                'order_placed',
                f'New order received — {instance.order_number}',
                [email],
                {'order': instance, 'recipient': 'artisan'},
            )
        return

    old = getattr(instance, '_old_status', None)
    if old and old != instance.status:
        send_templated_mail(
            'order_status_changed',
            f'Order {instance.order_number} is now {instance.get_status_display()}',
            [instance.buyer.email],
            {'order': instance, 'old_status': old, 'new_status': instance.status},
        )


# ------------------------------------------------------------------ #
#  Artisan verification
# ------------------------------------------------------------------ #

@receiver(pre_save, sender=ArtisanProfile)
def _cache_old_verified(sender, instance, **kwargs):
    if not instance.pk:
        instance._old_is_verified = False
        return
    try:
        instance._old_is_verified = (
            ArtisanProfile.objects.only('is_verified').get(pk=instance.pk).is_verified
        )
    except ArtisanProfile.DoesNotExist:
        instance._old_is_verified = False


@receiver(post_save, sender=ArtisanProfile)
def _artisan_post_save(sender, instance, created, **kwargs):
    was = getattr(instance, '_old_is_verified', False)
    if not was and instance.is_verified:
        send_templated_mail(
            'artisan_verified',
            'Your CraftHive store is verified',
            [instance.user.email],
            {'artisan': instance},
        )
