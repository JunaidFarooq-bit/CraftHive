from django.contrib import admin
from django.utils import timezone
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model  = OrderItem
    extra  = 0
    readonly_fields = ('product', 'quantity', 'unit_price', 'subtotal')

    def subtotal(self, obj):
        return f'PKR {obj.subtotal:,.0f}'


def mark_payment_verified(modeladmin, request, queryset):
    queryset.update(status=Order.Status.PAYMENT_VERIFIED, payment_verified_at=timezone.now())
    modeladmin.message_user(request, f'{queryset.count()} order(s) marked as payment verified.')
mark_payment_verified.short_description = 'Mark payment as Verified'


def mark_shipped(modeladmin, request, queryset):
    queryset.update(status=Order.Status.SHIPPED)
    modeladmin.message_user(request, f'{queryset.count()} order(s) marked as Shipped.')
mark_shipped.short_description = 'Mark as Shipped'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display   = ('order_number', 'buyer', 'total_amount', 'status', 'payment_method', 'created_at')
    list_filter    = ('status', 'payment_method', 'created_at')
    search_fields  = ('order_number', 'buyer__email', 'shipping_name', 'shipping_phone')
    readonly_fields = ('order_number', 'created_at', 'updated_at', 'payment_verified_at')
    actions = [mark_payment_verified, mark_shipped]
    inlines = [OrderItemInline]

    fieldsets = (
        ('Order Info', {
            'fields': ('order_number', 'buyer', 'status', 'total_amount'),
        }),
        ('Payment', {
            'fields': ('payment_method', 'payment_proof', 'payment_verified_at'),
        }),
        ('Shipping', {
            'fields': ('shipping_name', 'shipping_phone', 'shipping_address', 'shipping_city'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display  = ('order', 'product', 'quantity', 'unit_price')
    search_fields = ('order__order_number', 'product__title')
    readonly_fields = ('order', 'product', 'quantity', 'unit_price')