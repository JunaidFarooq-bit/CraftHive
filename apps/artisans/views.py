from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView,
)

from apps.core.mixins import ArtisanRequiredMixin, OwnershipMixin
from apps.orders.models import Order
from apps.products.models import Product
from apps.products.forms import ProductForm

from .forms import ArtisanProfileForm, ArtisanOrderStatusForm
from .models import ArtisanProfile


# ------------------------------------------------------------------ #
#  Internal helpers
# ------------------------------------------------------------------ #

def _orders_for_artisan(profile):
    """All orders that contain at least one product from this artisan."""
    product_ids = Product.objects.for_artisan(profile).values_list('id', flat=True)
    return (
        Order.objects
        .filter(items__product_id__in=product_ids)
        .distinct()
        .select_related('buyer')
    )


# ------------------------------------------------------------------ #
#  Dashboard
# ------------------------------------------------------------------ #

class ArtisanDashboardView(ArtisanRequiredMixin, TemplateView):
    template_name = 'artisans/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # The post_save signal guarantees an ArtisanProfile exists.
        profile = self.request.user.artisan_profile
        products = Product.objects.for_artisan(profile)
        orders   = _orders_for_artisan(profile)

        ctx.update({
            'profile':         profile,
            'total_products':  products.filter(is_active=True).count(),
            'total_orders':    orders.count(),
            'pending_orders':  orders.filter(status=Order.Status.PAYMENT_VERIFIED).count(),
            'recent_orders':   orders.order_by('-created_at')[:5],
        })
        return ctx


# ------------------------------------------------------------------ #
#  Artisan Profile Edit
# ------------------------------------------------------------------ #

class ArtisanProfileUpdateView(ArtisanRequiredMixin, UpdateView):
    model         = ArtisanProfile
    form_class    = ArtisanProfileForm
    template_name = 'artisans/profile_form.html'
    success_url   = reverse_lazy('artisans:dashboard')

    def get_object(self, queryset=None):
        return self.request.user.artisan_profile

    def form_valid(self, form):
        messages.success(self.request, 'Store profile updated.')
        return super().form_valid(form)


# ------------------------------------------------------------------ #
#  Public Store Page
# ------------------------------------------------------------------ #

class ArtisanStoreView(DetailView):
    model               = ArtisanProfile
    template_name       = 'artisans/store.html'
    context_object_name = 'artisan'
    slug_url_kwarg      = 'slug'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['products'] = (
            Product.objects.active()
            .filter(artisan=self.object)
            .order_by('-created_at')
        )
        return ctx


# ------------------------------------------------------------------ #
#  Product CRUD (artisan-owned)
# ------------------------------------------------------------------ #

class ArtisanProductListView(ArtisanRequiredMixin, ListView):
    model               = Product
    template_name       = 'artisans/product_list.html'
    context_object_name = 'products'
    paginate_by         = 20

    def get_queryset(self):
        return (
            Product.objects
            .for_artisan(self.request.user.artisan_profile)
            .order_by('-created_at')
        )


class ProductCreateView(ArtisanRequiredMixin, CreateView):
    model         = Product
    form_class    = ProductForm
    template_name = 'artisans/product_form.html'
    success_url   = reverse_lazy('artisans:product_list')

    def form_valid(self, form):
        form.instance.artisan = self.request.user.artisan_profile
        messages.success(self.request, 'Product listed successfully.')
        return super().form_valid(form)


class ProductUpdateView(ArtisanRequiredMixin, OwnershipMixin, UpdateView):
    model          = Product
    form_class     = ProductForm
    template_name  = 'artisans/product_form.html'
    slug_url_kwarg = 'slug'
    success_url    = reverse_lazy('artisans:product_list')

    def get_queryset(self):
        # Scope to this artisan's products only — prevents slug enumeration.
        return Product.objects.for_artisan(self.request.user.artisan_profile)

    def form_valid(self, form):
        messages.success(self.request, 'Product updated.')
        return super().form_valid(form)


class ProductDeleteView(ArtisanRequiredMixin, OwnershipMixin, DeleteView):
    """
    Soft delete: keeps the row (so order history stays intact) and only
    flips ``is_active`` to False. Uses DeleteView so the GET/POST flow
    matches Django convention; the actual deletion is overridden.
    """
    model          = Product
    template_name  = 'artisans/product_confirm_delete.html'
    slug_url_kwarg = 'slug'
    success_url    = reverse_lazy('artisans:product_list')

    def get_queryset(self):
        return Product.objects.for_artisan(self.request.user.artisan_profile)

    def form_valid(self, form):
        # DeleteView calls form_valid on POST; do soft-delete instead of hard delete.
        product = self.get_object()
        product.is_active = False
        product.save(update_fields=['is_active', 'updated_at'])
        messages.success(
            self.request,
            f'"{product.title}" has been removed from your store.',
        )
        return redirect(self.success_url)


# ------------------------------------------------------------------ #
#  Order Management (artisan sees orders for their products)
# ------------------------------------------------------------------ #

class ArtisanOrderListView(ArtisanRequiredMixin, ListView):
    model               = Order
    template_name       = 'artisans/order_list.html'
    context_object_name = 'orders'
    paginate_by         = 20

    def get_queryset(self):
        return _orders_for_artisan(self.request.user.artisan_profile).order_by('-created_at')


class ArtisanOrderUpdateView(ArtisanRequiredMixin, UpdateView):
    """
    Lets an artisan move an order to Processing or Shipped only.
    Other transitions (cancel, payment verification) belong to admin.
    """
    model          = Order
    form_class     = ArtisanOrderStatusForm
    template_name  = 'artisans/order_status_form.html'
    slug_field     = 'order_number'
    slug_url_kwarg = 'order_number'
    success_url    = reverse_lazy('artisans:order_list')

    def get_queryset(self):
        return _orders_for_artisan(self.request.user.artisan_profile)

    def get_form_kwargs(self):
        # ArtisanOrderStatusForm is a plain Form, not a ModelForm — strip instance.
        kwargs = super().get_form_kwargs()
        kwargs.pop('instance', None)
        kwargs.setdefault('initial', {})
        kwargs['initial']['status'] = self.object.status
        return kwargs

    def form_valid(self, form):
        new_status = form.cleaned_data['status']
        self.object.status = new_status
        self.object.save(update_fields=['status', 'updated_at'])
        messages.success(
            self.request,
            f'Order {self.object.order_number} is now {self.object.get_status_display()}.',
        )
        return redirect(self.success_url)
