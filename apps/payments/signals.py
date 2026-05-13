"""
Payment signals — fire transactional emails on success / failure.
"""
from __future__ import annotations

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.notifications.emails import send_templated_mail

from .models import Payment


@receiver(pre_save, sender=Payment)
def _cache_old_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._old_status = None
        return
    try:
        instance._old_status = Payment.objects.only('status').get(pk=instance.pk).status
    except Payment.DoesNotExist:
        instance._old_status = None


@receiver(post_save, sender=Payment)
def _payment_email_on_terminal(sender, instance, created, **kwargs):
    if created:
        return  # nothing to email about an INITIATED row

    old = getattr(instance, '_old_status', None)
    if old == instance.status:
        return

    order = instance.order
    if instance.status == Payment.Status.SUCCESS:
        send_templated_mail(
            'payment_success',
            f'Payment received — {order.order_number}',
            [order.buyer.email],
            {'payment': instance, 'order': order},
        )
    elif instance.status in (Payment.Status.FAILED, Payment.Status.CANCELLED):
        send_templated_mail(
            'payment_failed',
            f'Payment unsuccessful — {order.order_number}',
            [order.buyer.email],
            {'payment': instance, 'order': order},
        )
