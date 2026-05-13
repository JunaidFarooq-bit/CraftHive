from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display  = ('product', 'buyer', 'rating', 'title', 'created_at')
    list_filter   = ('rating', 'created_at')
    search_fields = ('product__title', 'buyer__email', 'title', 'body')
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ('buyer', 'product')
