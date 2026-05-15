"""Template context shared across storefront pages."""

from apps.products.models import Category


def navigation_categories(request):
    """Top-level categories for header dropdowns (lightweight query)."""
    return {
        'nav_categories': (
            Category.objects.filter(parent=None)
            .order_by('name')
            .prefetch_related('children')
        ),
    }
