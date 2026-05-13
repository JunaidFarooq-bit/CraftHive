from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model  = Review
        fields = ['rating', 'title', 'body']
        widgets = {
            'rating': forms.RadioSelect(choices=Review.RATING_CHOICES),
            'title':  forms.TextInput(attrs={'placeholder': 'Sum up your experience in one line'}),
            'body':   forms.Textarea(attrs={'rows': 5,
                                            'placeholder': 'How was the quality? The packaging? The artisan?'}),
        }
