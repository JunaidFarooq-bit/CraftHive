from django import forms
from django.conf import settings

from .models import ArtisanProfile


class ArtisanProfileForm(forms.ModelForm):
    class Meta:
        model  = ArtisanProfile
        fields = ['store_name', 'bio', 'cnic_number', 'profile_picture']
        widgets = {
            'bio':         forms.Textarea(attrs={'rows': 4, 'maxlength': 1000}),
            'cnic_number': forms.TextInput(attrs={'placeholder': '12345-1234567-1'}),
        }

    def clean_profile_picture(self):
        image = self.cleaned_data.get('profile_picture')
        if image and hasattr(image, 'content_type'):
            if image.content_type not in settings.ALLOWED_IMAGE_TYPES:
                raise forms.ValidationError('Only JPEG, PNG, and WebP images are allowed.')
            if image.size > settings.MAX_UPLOAD_SIZE:
                raise forms.ValidationError('Image must be smaller than 5 MB.')
        return image


class ArtisanOrderStatusForm(forms.Form):
    """
    Status update form scoped to the only transitions an artisan is
    allowed to perform: Processing or Shipped. Anything else is filtered
    out of the dropdown so the user can't even submit an invalid value.
    """

    # Imported lazily to avoid app-loading order issues
    def __init__(self, *args, **kwargs):
        from apps.orders.models import Order
        super().__init__(*args, **kwargs)
        self.fields['status'] = forms.ChoiceField(
            choices=[
                (Order.Status.PROCESSING, Order.Status.PROCESSING.label),
                (Order.Status.SHIPPED,    Order.Status.SHIPPED.label),
            ],
            label='New status',
        )
