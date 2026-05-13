from django.contrib import admin
from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display        = ('name', 'parent', 'slug')
    search_fields       = ('name',)
    prepopulated_fields = {'slug': ('name',)}


def activate_products(modeladmin, request, queryset):
    queryset.update(is_active=True)
    modeladmin.message_user(request, f'{queryset.count()} product(s) activated.')
activate_products.short_description = 'Activate selected products'


def deactivate_products(modeladmin, request, queryset):
    queryset.update(is_active=False)
    modeladmin.message_user(request, f'{queryset.count()} product(s) deactivated.')
deactivate_products.short_description = 'Deactivate selected products (soft delete)'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display   = ('title', 'artisan', 'category', 'price', 'stock_quantity', 'is_active', 'created_at')
    list_filter    = ('is_active', 'category', 'artisan__is_verified')
    search_fields  = ('title', 'description', 'artisan__store_name')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at')
    actions = [activate_products, deactivate_products]

    fieldsets = (
        ('Product Info', {
            'fields': ('artisan', 'category', 'title', 'slug', 'description', 'image'),
        }),
        ('Pricing & Stock', {
            'fields': ('price', 'stock_quantity', 'is_active'),
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
        }),
    )