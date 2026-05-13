"""
Cart utility class.
Cart is stored in the session as:
  {
    'str(product_id)': {
        'qty': int,
        'price': str,        # DecimalField → str for JSON-safe session storage
        'title': str,
        'image': str,        # relative URL or empty string
    },
    ...
  }
"""

from decimal import Decimal
from django.conf import settings
from apps.products.models import Product

CART_SESSION_KEY = 'crafthive_cart'


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_KEY)
        if cart is None:
            cart = self.session[CART_SESSION_KEY] = {}
        self.cart = cart

    # ------------------------------------------------------------------ #
    #  Mutators
    # ------------------------------------------------------------------ #

    def add(self, product, quantity=1, override_qty=False):
        """
        Add a product or update its quantity.
        override_qty=True: set quantity absolutely (used by update form).
        """
        key = str(product.pk)
        if key not in self.cart:
            self.cart[key] = {
                'qty':   0,
                'price': str(product.price),
                'title': product.title,
                'image': product.image.url if product.image else '',
                'slug':  product.slug,
            }

        if override_qty:
            self.cart[key]['qty'] = quantity
        else:
            self.cart[key]['qty'] += quantity

        # Cap at available stock
        if self.cart[key]['qty'] > product.stock_quantity:
            self.cart[key]['qty'] = product.stock_quantity

        self._save()

    def remove(self, product_id):
        key = str(product_id)
        if key in self.cart:
            del self.cart[key]
            self._save()

    def clear(self):
        self.session[CART_SESSION_KEY] = {}
        self._save()

    def _save(self):
        self.session.modified = True

    # ------------------------------------------------------------------ #
    #  Computed properties
    # ------------------------------------------------------------------ #

    def __iter__(self):
        """Yield cart items enriched with subtotal."""
        for key, item in self.cart.items():
            item = item.copy()
            item['product_id'] = key
            item['subtotal'] = Decimal(item['price']) * item['qty']
            yield item

    def __len__(self):
        return sum(item['qty'] for item in self.cart.values())

    @property
    def total(self):
        return sum(Decimal(item['price']) * item['qty'] for item in self.cart.values())

    @property
    def is_empty(self):
        return len(self.cart) == 0

    def product_ids(self):
        """Return the keys (string product ids) currently in the cart."""
        return list(self.cart.keys())