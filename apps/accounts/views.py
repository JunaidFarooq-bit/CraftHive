from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import UpdateView
from django.urls import reverse_lazy
from .models import CustomUser
from .forms import ProfileUpdateForm


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model         = CustomUser
    form_class    = ProfileUpdateForm
    template_name = 'accounts/profile.html'
    success_url   = reverse_lazy('accounts:profile')

    def get_object(self):
        # Always edit the currently logged-in user — no PK in URL
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Profile updated successfully.')
        return super().form_valid(form)