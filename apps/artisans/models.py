from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.products.models import _resize_image_field


class ArtisanProfile(models.Model):
    """
    One-to-one extension of CustomUser for artisan-specific data.
    Created automatically via signal when user_type == 'artisan'.
    """

    user = models.OneToOneField(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='artisan_profile',
    )
    store_name = models.CharField(max_length=150, unique=True, db_index=True)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    bio = models.TextField(max_length=1000, blank=True)

    # CNIC stored as plain text here.
    # TODO: Replace CharField with django-cryptography EncryptedCharField
    # once django-cryptography is confirmed compatible with Django 5.x:
    # from django_cryptography.fields import encrypt
    # cnic_number = encrypt(models.CharField(max_length=15, blank=True))
    cnic_number = models.CharField(
        max_length=15,
        blank=True,
        help_text='Format: 12345-1234567-1',
    )

    profile_picture = models.ImageField(
        upload_to='artisans/profiles/%Y/%m/',
        null=True,
        blank=True,
    )
    is_verified = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Toggled by admin after CNIC verification.',
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Artisan Profile'
        verbose_name_plural = 'Artisan Profiles'
        ordering = ['-created_at']

    def __str__(self):
        return self.store_name

    def save(self, *args, **kwargs):
        # Auto-generate slug from store_name on first save
        if not self.slug:
            base_slug = slugify(self.store_name)
            slug = base_slug
            counter = 1
            while ArtisanProfile.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug

        update_fields = kwargs.get('update_fields')
        should_process_image = self.profile_picture and (
            update_fields is None or 'profile_picture' in update_fields
        )

        super().save(*args, **kwargs)

        if should_process_image and _resize_image_field(self.profile_picture, max_size=(600, 600)):
            super().save(update_fields=['profile_picture'])

    def get_absolute_url(self):
        return reverse('artisans:store', kwargs={'slug': self.slug})

    @property
    def total_products(self):
        """Returns count of active products for this artisan."""
        return self.products.filter(is_active=True).count()

    @property
    def display_name(self):
        return self.store_name or self.user.full_name