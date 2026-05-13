from django.contrib import admin

from .models import WishlistItem


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display  = ('user', 'product', 'added_at')
    list_filter   = ('added_at',)
    search_fields = ('user__email', 'product__title')
    readonly_fields = ('added_at',)
    autocomplete_fields = ('user', 'product')
