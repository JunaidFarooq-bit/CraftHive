from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.shortcuts import redirect


class ArtisanRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Allow access only to users with user_type == 'artisan'.
    Redirects non-artisans to home with an error message.
    """

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_artisan

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        messages.error(self.request, 'This area is for artisans only.')
        return redirect('products:home')


class BuyerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Allow access only to users with user_type == 'buyer'.
    Artisans cannot place orders (keeps the marketplace clean).
    """

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_buyer

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        messages.error(self.request, 'Artisans cannot place orders. Use a buyer account.')
        return redirect('products:home')


class OwnershipMixin(UserPassesTestMixin):
    """
    Ensures the logged-in artisan owns the object being accessed.
    The view must implement get_object().
    """

    def test_func(self):
        obj = self.get_object()
        # Works for Product (obj.artisan.user) and ArtisanProfile (obj.user)
        if hasattr(obj, 'artisan'):
            return obj.artisan.user == self.request.user
        if hasattr(obj, 'user'):
            return obj.user == self.request.user
        return False

    def handle_no_permission(self):
        messages.error(self.request, 'You do not have permission to edit this item.')
        return redirect('artisans:dashboard')