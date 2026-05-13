from django.urls import path

from . import views

app_name = 'wishlist'

urlpatterns = [
    path('',                          views.WishlistView.as_view(),       name='list'),
    path('toggle/<int:product_id>/',  views.WishlistToggleView.as_view(), name='toggle'),
    path('remove/<int:product_id>/',  views.WishlistRemoveView.as_view(), name='remove'),
]
