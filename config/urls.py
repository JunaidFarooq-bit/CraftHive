from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from decouple import config

urlpatterns = [
    # Custom admin URL from .env (hides /admin/ from bots)
    path(config('ADMIN_URL', default='admin/'), admin.site.urls),

    # django-allauth handles registration, login, email verification, password reset
    path('accounts/', include('allauth.urls')),

    # Local apps
    path('', include('apps.products.urls', namespace='products')),
    path('artisan/', include('apps.artisans.urls', namespace='artisans')),
    path('orders/', include('apps.orders.urls', namespace='orders')),
    path('accounts/', include('apps.accounts.urls', namespace='accounts')),
    path('wishlist/', include('apps.wishlist.urls', namespace='wishlist')),
    path('reviews/',  include('apps.reviews.urls',  namespace='reviews')),
    path('payments/', include('apps.payments.urls', namespace='payments')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

    # django-debug-toolbar
    try:
        import debug_toolbar
        urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
    except ImportError:
        pass