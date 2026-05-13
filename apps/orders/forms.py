from django import forms

from .models import Order


class ShippingForm(forms.ModelForm):
    """Step 1 of checkout — shipping details."""

    class Meta:
        model  = Order
        fields = ['shipping_name', 'shipping_phone', 'shipping_address', 'shipping_city']
        widgets = {
            'shipping_address': forms.Textarea(attrs={'rows': 3}),
            'shipping_phone':   forms.TextInput(attrs={'placeholder': '+92XXXXXXXXXX'}),
        }
        labels = {
            'shipping_name':    'Full name',
            'shipping_phone':   'Phone number',
            'shipping_address': 'Street address',
            'shipping_city':    'City',
        }


class PaymentForm(forms.Form):
    """
    Step 2 of checkout — buyer picks an online payment method.

    The legacy "bank transfer + screenshot proof" option has been
    removed; the order is handed off to the chosen gateway after
    submission.
    """

    PAYMENT_CHOICES = [
        (Order.PaymentMethod.JAZZCASH,  'JazzCash Mobile Account'),
        (Order.PaymentMethod.EASYPAISA, 'EasyPaisa'),
        (Order.PaymentMethod.CARD,      'Debit / Credit Card'),
    ]

    payment_method = forms.ChoiceField(
        choices=PAYMENT_CHOICES,
        widget=forms.RadioSelect,
        label='Pay with',
        initial=Order.PaymentMethod.CARD,
    )
