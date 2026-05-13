from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CustomUser


@receiver(post_save, sender=CustomUser)
def ensure_artisan_profile(sender, instance, created, **kwargs):
    """
    Ensure every artisan user has an ArtisanProfile.

    Fires on every save; covers:
      * brand-new artisan signup,
      * existing buyer who later switches to artisan.
    The store_name defaults to the user's full name or email so admin
    actions never fail on the unique constraint.
    """
    if not instance.is_artisan:
        return

    # Import here to avoid circular imports
    from apps.artisans.models import ArtisanProfile

    default_store = (instance.get_full_name() or instance.email).strip()[:150]
    ArtisanProfile.objects.get_or_create(
        user=instance,
        defaults={'store_name': default_store or f'store-{instance.pk}'},
    )