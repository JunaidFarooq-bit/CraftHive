from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView, ListView

from apps.core.mixins import BuyerRequiredMixin
from apps.products.models import Product

from .cart import Cart
from .forms import PaymentForm, ShippingForm
from .models import Order, OrderItem


# ------------------------------------------------------------------ #
#  Cart Views
# ------------------------------------------------------------------ #

class CartView(LoginRequiredMixin, View):
    template_name = 'orders/cart.html'

    def get(self, request):
        cart = Cart(request)
        return render(request, self.template_name, {'cart': cart})


class AddToCartView(LoginRequiredMixin, View):
    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id, is_active=True)

        if not product.is_in_stock:
            messages.error(request, f'"{product.title}" is out of stock.')
            return redirect('products:detail', slug=product.slug)

        cart = Cart(request)
        cart.add(product, quantity=1)
        messages.success(request, f'"{product.title}" added to your cart.')
        return redirect('products:detail', slug=product.slug)


class UpdateCartView(LoginRequiredMixin, View):
    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id)
        cart    = Cart(request)
        try:
            qty = int(request.POST.get('quantity', 1))
        except (TypeError, ValueError):
            qty = 1

        if qty < 1:
            cart.remove(product_id)
            messages.info(request, f'"{product.title}" removed from cart.')
        else:
            cart.add(product, quantity=qty, override_qty=True)
            messages.success(request, 'Cart updated.')

        return redirect('orders:cart')


class RemoveFromCartView(LoginRequiredMixin, View):
    def post(self, request, product_id):
        cart = Cart(request)
        cart.remove(product_id)
        messages.info(request, 'Item removed from cart.')
        return redirect('orders:cart')


# ------------------------------------------------------------------ #
#  Checkout (multi-step using session state)
# ------------------------------------------------------------------ #

class CheckoutView(BuyerRequiredMixin, View):
    """
    Two-step session-backed checkout:
      step 1: shipping details
      step 2: payment method + proof upload
    On final submit the cart is converted to an Order + OrderItems
    inside a single transaction with row-level locks on each Product so
    two concurrent buyers cannot oversell the same stock.
    """

    template = 'orders/checkout.html'

    # ---- GET ---------------------------------------------------------
    def get(self, request):
        cart = Cart(request)
        if cart.is_empty:
            messages.warning(request, 'Your cart is empty.')
            return redirect('orders:cart')

        step = request.session.get('checkout_step', 1)
        ctx = {'cart': cart, 'step': step}

        if step == 1:
            ctx['shipping_form'] = ShippingForm()
        else:
            ctx['payment_form']  = PaymentForm()
            ctx['shipping_data'] = request.session.get('checkout_shipping', {})

        return render(request, self.template, ctx)

    # ---- POST --------------------------------------------------------
    def post(self, request):
        cart = Cart(request)
        if cart.is_empty:
            return redirect('orders:cart')

        step = request.session.get('checkout_step', 1)

        if step == 1:
            return self._handle_shipping(request, cart)
        return self._handle_payment(request, cart)

    # ---- Helpers -----------------------------------------------------
    def _handle_shipping(self, request, cart):
        form = ShippingForm(request.POST)
        if form.is_valid():
            request.session['checkout_shipping'] = form.cleaned_data
            request.session['checkout_step']     = 2
            return redirect('orders:checkout')
        return render(request, self.template, {
            'cart': cart, 'step': 1, 'shipping_form': form,
        })

    def _handle_payment(self, request, cart):
        form = PaymentForm(request.POST)
        shipping = request.session.get('checkout_shipping', {})

        if not form.is_valid():
            return render(request, self.template, {
                'cart': cart, 'step': 2,
                'payment_form': form,
                'shipping_data': shipping,
            })

        try:
            order = self._place_order(request, cart, form, shipping)
        except _OutOfStock as exc:
            messages.error(request, str(exc))
            return redirect('orders:cart')

        # Cleanup cart + session
        cart.clear()
        request.session.pop('checkout_step', None)
        request.session.pop('checkout_shipping', None)

        # Hand off to the payments app: it creates a Payment row and
        # redirects (or auto-submits a form) to the chosen gateway.
        return self._post_to_initiate(request, order)

    def _post_to_initiate(self, request, order):
        """
        Render a tiny auto-submit form that POSTs to /payments/initiate/.
        We use POST so the gateway selection survives reloads/back-button
        and so the initiate URL itself only accepts POST.
        """
        return render(request, 'orders/redirect_to_payment.html', {
            'order':   order,
            'gateway': order.payment_method,
            'action':  reverse('payments:initiate', kwargs={'order_number': order.order_number}),
        })

    @transaction.atomic
    def _place_order(self, request, cart, form, shipping):
        # 1. Lock every product in the cart for the duration of the txn.
        product_ids = [int(key) for key in cart.product_ids()]
        locked = {
            p.pk: p
            for p in Product.objects.select_for_update().filter(pk__in=product_ids)
        }

        # 2. Re-check stock against the freshly-locked rows.
        for item in cart:
            pid = int(item['product_id'])
            product = locked.get(pid)
            if product is None or not product.is_active:
                raise _OutOfStock(f'"{item["title"]}" is no longer available.')
            if product.stock_quantity < item['qty']:
                raise _OutOfStock(
                    f'Only {product.stock_quantity} unit(s) of "{product.title}" left in stock.'
                )

        # 3. Create the order.
        order = Order.objects.create(
            buyer            = request.user,
            total_amount     = cart.total,
            status           = Order.Status.AWAITING_PAYMENT,
            payment_method   = form.cleaned_data['payment_method'],
            shipping_name    = shipping.get('shipping_name', ''),
            shipping_phone   = shipping.get('shipping_phone', ''),
            shipping_address = shipping.get('shipping_address', ''),
            shipping_city    = shipping.get('shipping_city', ''),
        )

        # 4. Create OrderItems and decrement stock atomically.
        for item in cart:
            product = locked[int(item['product_id'])]
            OrderItem.objects.create(
                order      = order,
                product    = product,
                quantity   = item['qty'],
                unit_price = Decimal(item['price']),
            )
            product.stock_quantity = product.stock_quantity - item['qty']
            product.save(update_fields=['stock_quantity', 'updated_at'])

        return order


class _OutOfStock(Exception):
    """Raised inside the checkout transaction to roll back on stock issues."""


# ------------------------------------------------------------------ #
#  Order Confirmation & History
# ------------------------------------------------------------------ #

class OrderConfirmationView(LoginRequiredMixin, DetailView):
    model               = Order
    template_name       = 'orders/confirmation.html'
    context_object_name = 'order'
    slug_field          = 'order_number'
    slug_url_kwarg      = 'order_number'

    def get_queryset(self):
        # Buyers can only see their own orders
        return Order.objects.filter(buyer=self.request.user).prefetch_related('items__product')


class OrderHistoryView(LoginRequiredMixin, ListView):
    model               = Order
    template_name       = 'orders/history.html'
    context_object_name = 'orders'
    paginate_by         = 10

    def get_queryset(self):
        return (
            Order.objects
            .filter(buyer=self.request.user)
            .prefetch_related('items__product')
            .order_by('-created_at')
        )
