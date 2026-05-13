from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display  = ('transaction_ref', 'order', 'gateway', 'status', 'amount', 'is_test', 'created_at')
    list_filter   = ('status', 'gateway', 'is_test', 'created_at')
    search_fields = ('transaction_ref', 'gateway_ref', 'order__order_number')
    readonly_fields = (
        'transaction_ref', 'gateway_ref', 'created_at', 'updated_at', 'completed_at',
        'initiate_payload', 'last_response', 'attempts', 'error_code', 'error_message',
    )
    autocomplete_fields = ('order',)
