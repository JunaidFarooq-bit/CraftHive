from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import ListView

from apps.products.models import Product

from .models import WishlistItem


def _safe_next(request, default):
    """
    Return ``request.POST['next']`` only if it points to our own host.
    Falls back to ``default`` for missing or off-site values.
    """
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt and nxt.startswith('/') and not nxt.startswith('//'):
        return nxt
    return default


class WishlistView(LoginRequiredMixin, ListView):
    """List the buyer's saved products, newest first."""
    template_name       = 'wishlist/list.html'
    context_object_name = 'items'
    paginate_by         = 24

    def get_queryset(self):
        return (
            WishlistItem.objects
            .filter(user=self.request.user)
            .select_related('product', 'product__artisan', 'product__category')
        )


class WishlistToggleView(LoginRequiredMixin, View):
    """
    POST-only single endpoint that adds a product to the wishlist if it
    isn't already there, or removes it if it is. Redirects back to the
    page the user came from (with a flash message).
    """

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id, is_active=True)

        item, created = WishlistItem.objects.get_or_create(
            user=request.user, product=product
        )

        if created:
            messages.success(request, f'"{product.title}" saved to your wishlist.')
        else:
            item.delete()
            messages.info(request, f'"{product.title}" removed from your wishlist.')

        fallback = reverse('wishlist:list')
        return redirect(_safe_next(request, fallback))


class WishlistRemoveView(LoginRequiredMixin, View):
    """POST-only — explicit remove (used from the wishlist page itself)."""

    def post(self, request, product_id):
        WishlistItem.objects.filter(user=request.user, product_id=product_id).delete()
        messages.info(request, 'Removed from wishlist.')
        return redirect(_safe_next(request, reverse('wishlist:list')))
