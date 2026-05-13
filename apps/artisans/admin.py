from django.contrib import admin
from django.utils import timezone
from .models import ArtisanProfile


def verify_artisans(modeladmin, request, queryset):
    """Bulk action: mark selected artisans as verified."""
    now = timezone.now()
    queryset.update(is_verified=True, verified_at=now)
    modeladmin.message_user(request, f'{queryset.count()} artisan(s) verified successfully.')

verify_artisans.short_description = 'Mark selected artisans as Verified'


def unverify_artisans(modeladmin, request, queryset):
    queryset.update(is_verified=False, verified_at=None)
    modeladmin.message_user(request, f'{queryset.count()} artisan(s) unverified.')

unverify_artisans.short_description = 'Revoke verification'


@admin.register(ArtisanProfile)
class ArtisanProfileAdmin(admin.ModelAdmin):
    list_display  = ('store_name', 'user', 'is_verified', 'verified_at', 'total_products', 'created_at')
    list_filter   = ('is_verified',)
    search_fields = ('store_name', 'user__email', 'cnic_number')
    prepopulated_fields = {'slug': ('store_name',)}
    readonly_fields = ('created_at', 'verified_at', 'total_products')
    actions = [verify_artisans, unverify_artisans]

    fieldsets = (
        ('Store Info', {
            'fields': ('user', 'store_name', 'slug', 'bio', 'profile_picture'),
        }),
        ('Verification', {
            'fields': ('cnic_number', 'is_verified', 'verified_at'),
        }),
        ('Metadata', {
            'fields': ('created_at',),
        }),
    )