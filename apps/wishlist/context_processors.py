from .models import WishlistItem


def wishlist_ids(request):
    """
    Inject ``wishlist_product_ids`` (a set of product PKs) and
    ``wishlist_count`` into every template context for buyers.

    For anonymous users and artisans the set is empty — heart buttons
    will simply render in their "outline" state and link to login.

    Cost: one query per request (cached on the request object), only
    when the user is an authenticated buyer.
    """
    user = getattr(request, 'user', None)
    if not (user and user.is_authenticated and getattr(user, 'is_buyer', False)):
        return {'wishlist_product_ids': set(), 'wishlist_count': 0}

    cached = getattr(request, '_wishlist_ids_cache', None)
    if cached is None:
        cached = set(
            WishlistItem.objects
            .filter(user=user)
            .values_list('product_id', flat=True)
        )
        request._wishlist_ids_cache = cached

    return {
        'wishlist_product_ids': cached,
        'wishlist_count':       len(cached),
    }
