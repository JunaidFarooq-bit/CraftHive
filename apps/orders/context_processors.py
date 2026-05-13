from .cart import Cart


def cart_count(request):
    """Injects cart item count into every template context (for navbar badge)."""
    cart = Cart(request)
    return {'cart_count': len(cart)}