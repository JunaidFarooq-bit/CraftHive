from django.db.models import Q
from django.templatetags.static import static
from django.views.generic import DetailView, ListView

from .forms import ProductSearchForm
from .models import Category, Product

# Editorial imagery when categories have no product photos yet (warm, organic stock).
_LANDING_HERO_IMAGE = 'img/landing-hero.jpg'
_CATEGORY_FALLBACK_IMAGES = [
    'https://images.unsplash.com/photo-1616046229478-9901c5536a45?auto=format&fit=crop&w=900&q=85',
    'https://images.unsplash.com/photo-1590874103328-eac38a683ce7?auto=format&fit=crop&w=900&q=85',
    'https://images.unsplash.com/photo-1515562141207-7a88fb7ce338?auto=format&fit=crop&w=900&q=85',
    'https://images.unsplash.com/photo-1556911220-e15b29be8c8f?auto=format&fit=crop&w=900&q=85',
    'https://images.unsplash.com/photo-1584990347449-a8ebe53ae128?auto=format&fit=crop&w=900&q=85',
    'https://images.unsplash.com/photo-1549465220-1a8b9238cd48?auto=format&fit=crop&w=900&q=85',
]


def _showcase_categories(limit=6):
    """
    Top-level categories with active product counts and a cover product image
    for the homepage category grid.
    """
    rows = []
    for i, cat in enumerate(Category.objects.filter(parent=None).order_by('name')[:limit]):
        qs = Product.objects.active().filter(
            Q(category=cat) | Q(category__parent=cat),
        )
        rows.append(
            {
                'category': cat,
                'count': qs.count(),
                'cover': qs.exclude(image='').first(),
                'fallback_image': _CATEGORY_FALLBACK_IMAGES[i % len(_CATEGORY_FALLBACK_IMAGES)],
            },
        )
    return rows


SORT_MAP = {
    'newest':     '-created_at',
    'price_asc':  'price',
    'price_desc': '-price',
    'name':       'title',
}


class ProductListView(ListView):
    """
    Home page — paginated, filterable, sortable product catalog.
    Only shows active products from verified artisans (via Product.objects.active()).
    """
    model               = Product
    template_name       = 'products/home.html'
    context_object_name = 'products'
    paginate_by         = 12

    def get_queryset(self):
        qs = Product.objects.active().select_related('artisan', 'category')
        form = ProductSearchForm(self.request.GET or None)

        if not form.is_valid():
            # Invalid filter values (e.g. bad price) — show unfiltered list,
            # the form errors render in the sidebar for the user to fix.
            return qs.order_by('-created_at')

        data = form.cleaned_data
        q         = data.get('q')
        category  = data.get('category')
        min_price = data.get('min_price')
        max_price = data.get('max_price')
        in_stock  = data.get('in_stock')
        sort      = data.get('sort') or 'newest'

        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(artisan__store_name__icontains=q)
            )
        if category:
            # Match the chosen category and any of its direct subcategories.
            qs = qs.filter(Q(category=category) | Q(category__parent=category))
        if min_price is not None:
            qs = qs.filter(price__gte=min_price)
        if max_price is not None:
            qs = qs.filter(price__lte=max_price)
        if in_stock:
            qs = qs.filter(stock_quantity__gt=0)

        return qs.order_by(SORT_MAP.get(sort, '-created_at'))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = ProductSearchForm(self.request.GET or None)
        ctx['search_form'] = form

        # Top-level categories for the primary pill bar.
        ctx['categories'] = (
            Category.objects.filter(parent=None).prefetch_related('children')
        )

        # Resolve the currently-selected category (handles both parent and child).
        selected_cat = None
        if form.is_valid():
            selected_cat = form.cleaned_data.get('category')
        ctx['selected_category'] = selected_cat
        ctx['selected_top_category'] = (
            selected_cat.parent if selected_cat and selected_cat.parent_id else selected_cat
        )

        # Active filter chips (label + querystring with that single key removed).
        ctx['active_chips'] = self._build_chip_list(form)

        # Querystring without `page` — used by pagination links to preserve filters.
        params = self.request.GET.copy()
        params.pop('page', None)
        ctx['querystring_no_page'] = params.urlencode()

        ctx['showcase_categories'] = _showcase_categories()
        ctx['landing_hero_image'] = static(_LANDING_HERO_IMAGE)

        return ctx

    # ------------------------------------------------------------------ #
    #  Helpers
    # ------------------------------------------------------------------ #

    def _build_chip_list(self, form):
        """
        Build a list of dicts: {label, remove_qs} representing the active
        filters so the template can render dismissable chips. ``remove_qs``
        is the full querystring with that one filter key stripped.
        """
        if not form.is_valid():
            return []

        data = form.cleaned_data
        chips = []

        def chip(field, label):
            params = self.request.GET.copy()
            params.pop(field, None)
            params.pop('page', None)
            chips.append({'label': label, 'remove_qs': params.urlencode()})

        if data.get('q'):
            chip('q', f'Search: "{data["q"]}"')
        if data.get('category'):
            chip('category', f'Category: {data["category"].name}')
        if data.get('min_price') is not None:
            chip('min_price', f'Min PKR {data["min_price"]:.0f}')
        if data.get('max_price') is not None:
            chip('max_price', f'Max PKR {data["max_price"]:.0f}')
        if data.get('in_stock'):
            chip('in_stock', 'In stock only')
        if data.get('sort') and data['sort'] != 'newest':
            label = dict(form.fields['sort'].choices).get(data['sort'], data['sort'])
            chip('sort', f'Sorted: {label}')

        return chips


class ProductDetailView(DetailView):
    model               = Product
    template_name       = 'products/detail.html'
    context_object_name = 'product'
    slug_url_kwarg      = 'slug'

    def get_queryset(self):
        # Public detail page: only show active products
        return Product.objects.active().select_related('artisan', 'artisan__user', 'category')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Lazy import to avoid a hard dependency between products and reviews
        from apps.reviews.models import Review, buyer_can_review

        ctx['related_products'] = (
            Product.objects.active()
            .filter(artisan=self.object.artisan)
            .exclude(pk=self.object.pk)[:4]
        )

        # Reviews block
        ctx['review_summary'] = Review.objects.aggregate_for_product(self.object)
        ctx['reviews']        = Review.objects.for_product(self.object)[:20]

        user = self.request.user
        ctx['user_review']   = (
            Review.objects.filter(buyer=user, product=self.object).first()
            if user.is_authenticated else None
        )
        ctx['can_review']    = ctx['user_review'] is None and buyer_can_review(user, self.object)

        return ctx
