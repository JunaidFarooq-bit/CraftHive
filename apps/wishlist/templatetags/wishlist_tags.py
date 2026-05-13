from django import template

register = template.Library()


@register.inclusion_tag('wishlist/_button.html', takes_context=True)
def wishlist_button(context, product, css_class=''):
    """
    Render a heart toggle button for a product. Reads
    ``wishlist_product_ids`` from context (populated by the
    ``apps.wishlist.context_processors.wishlist_ids`` processor).

    Usage::

        {% load wishlist_tags %}
        {% wishlist_button product %}
        {% wishlist_button product "wishlist-btn--floating" %}
    """
    request = context.get('request')
    user    = getattr(request, 'user', None)
    is_buyer = bool(user and user.is_authenticated and getattr(user, 'is_buyer', False))

    ids = context.get('wishlist_product_ids') or set()
    in_wishlist = product.pk in ids

    return {
        'product':     product,
        'is_buyer':    is_buyer,
        'in_wishlist': in_wishlist,
        'next':        request.get_full_path() if request else '',
        'css_class':   css_class,
    }
