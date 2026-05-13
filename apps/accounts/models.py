import re
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError


def validate_pakistani_phone(value):
    pattern = r'^\+92[0-9]{10}$'
    if not re.match(pattern, value):
        raise ValidationError(
            'Enter a valid Pakistani phone number in format: +92XXXXXXXXXX'
        )


class CustomUser(AbstractUser):

    class UserType(models.TextChoices):
        ARTISAN = 'artisan', 'Artisan'
        BUYER   = 'buyer',   'Buyer'

    user_type = models.CharField(
        max_length=10,
        choices=UserType.choices,
        default=UserType.BUYER,
        db_index=True,
    )
    phone_number = models.CharField(
        max_length=13,
        blank=True,
        validators=[validate_pakistani_phone],
        help_text='Format: +92XXXXXXXXXX',
    )
    is_email_verified = models.BooleanField(default=False)
    date_of_birth = models.DateField(null=True, blank=True)

    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(fields=['user_type']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return self.email

    @property
    def is_artisan(self):
        return self.user_type == self.UserType.ARTISAN

    @property
    def is_buyer(self):
        return self.user_type == self.UserType.BUYER

    @property
    def full_name(self):
        return self.get_full_name() or self.email