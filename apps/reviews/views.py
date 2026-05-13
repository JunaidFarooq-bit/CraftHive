from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, UpdateView

from apps.products.models import Product

from .forms import ReviewForm
from .models import Review, buyer_can_review


# ------------------------------------------------------------------ #
#  Mixins
# ------------------------------------------------------------------ #

class _ReviewOwnerMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Edit/Delete only by the review's author."""
    raise_exception = False

    def test_func(self):
        return self.get_object().buyer_id == self.request.user.id


# ------------------------------------------------------------------ #
#  Views
# ------------------------------------------------------------------ #

class ReviewCreateView(LoginRequiredMixin, CreateView):
    model         = Review
    form_class    = ReviewForm
    template_name = 'reviews/form.html'

    def dispatch(self, request, *args, **kwargs):
        self.product = get_object_or_404(
            Product, pk=kwargs['product_id'], is_active=True
        )

        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)

        # Block double-review (DB has unique_together but redirect early for UX).
        if Review.objects.filter(buyer=request.user, product=self.product).exists():
            messages.info(request, 'You have already reviewed this product. You can edit your review instead.')
            return redirect(self.product.get_absolute_url())

        # Purchase-verified gate
        if not buyer_can_review(request.user, self.product):
            messages.error(
                request,
                'Only buyers with a delivered order for this product can write a review.',
            )
            return redirect(self.product.get_absolute_url())

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['product'] = self.product
        ctx['mode']    = 'create'
        return ctx

    def form_valid(self, form):
        form.instance.buyer   = self.request.user
        form.instance.product = self.product
        messages.success(self.request, 'Thank you — your review has been published.')
        return super().form_valid(form)

    def get_success_url(self):
        return self.product.get_absolute_url()


class ReviewUpdateView(_ReviewOwnerMixin, UpdateView):
    model         = Review
    form_class    = ReviewForm
    template_name = 'reviews/form.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['product'] = self.object.product
        ctx['mode']    = 'edit'
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Your review has been updated.')
        return super().form_valid(form)

    def get_success_url(self):
        return self.object.product.get_absolute_url()

    def handle_no_permission(self):
        # 404 instead of 403 to avoid leaking who owns which review
        raise Http404


class ReviewDeleteView(_ReviewOwnerMixin, DeleteView):
    model         = Review
    template_name = 'reviews/confirm_delete.html'
    success_url   = reverse_lazy('products:home')

    def get_success_url(self):
        return self.object.product.get_absolute_url()

    def form_valid(self, form):
        messages.info(self.request, 'Your review has been removed.')
        return super().form_valid(form)

    def handle_no_permission(self):
        raise Http404
