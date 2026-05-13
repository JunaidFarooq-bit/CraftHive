from django import forms

from .models import CustomUser


USER_TYPE_CHOICES = [
    ('artisan', 'Artisan — I want to sell handmade products'),
    ('buyer',   'Buyer — I want to shop for handmade products'),
]


class CustomSignupForm(forms.Form):
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    user_type = forms.ChoiceField(
        choices=USER_TYPE_CHOICES,
        widget=forms.RadioSelect,
        initial='buyer',
        label='I want to register as',
    )
    phone_number = forms.CharField(
        max_length=13,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '+92XXXXXXXXXX'}),
    )

    def signup(self, request, user):
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.user_type = self.cleaned_data['user_type']
        user.phone_number = self.cleaned_data.get('phone_number', '')
        user.save()


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'phone_number', 'date_of_birth']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'phone_number':  forms.TextInput(attrs={'placeholder': '+92XXXXXXXXXX'}),
        }