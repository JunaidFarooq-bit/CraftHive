from django import forms
from django.conf import settings
from .models import Product, Category


class ProductForm(forms.ModelForm):
    """Used by artisans to create and update products."""

    class Meta:
        model  = Product
        fields = ['title', 'category', 'description', 'price', 'stock_quantity', 'image', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'price': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'content_type'):
            if image.content_type not in settings.ALLOWED_IMAGE_TYPES:
                raise forms.ValidationError('Only JPEG, PNG, and WebP images are allowed.')
            if image.size > settings.MAX_UPLOAD_SIZE:
                raise forms.ValidationError('Image must be smaller than 5 MB.')
        return image


class ProductSearchForm(forms.Form):
    """
    GET-based search and filter form. No JS required — all filtering
    happens server-side and survives reload, share, and back-button.
    """

    SORT_CHOICES = [
        ('newest',     'Newest first'),
        ('price_asc',  'Price: low to high'),
        ('price_desc', 'Price: high to low'),
        ('name',       'Name (A→Z)'),
    ]

    q = forms.CharField(
        required=False,
        label='Search',
        widget=forms.TextInput(attrs={'placeholder': 'Search handmade products…'}),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),  # accepts both parents and children
        required=False,
        empty_label='All Categories',
    )
    min_price = forms.DecimalField(required=False, min_value=0, label='Min price (PKR)')
    max_price = forms.DecimalField(required=False, min_value=0, label='Max price (PKR)')
    in_stock  = forms.BooleanField(required=False, label='In stock only')
    sort      = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial='newest',
    )

    def clean(self):
        cleaned = super().clean()
        lo = cleaned.get('min_price')
        hi = cleaned.get('max_price')
        if lo is not None and hi is not None and lo > hi:
            self.add_error('max_price', 'Max price must be greater than or equal to min price.')
        return cleaned