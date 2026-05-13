from django.urls import path
from . import views

app_name = 'artisans'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.ArtisanDashboardView.as_view(), name='dashboard'),

    # Store profile
    path('profile/edit/', views.ArtisanProfileUpdateView.as_view(), name='profile_edit'),

    # Public store page
    path('store/<slug:slug>/', views.ArtisanStoreView.as_view(), name='store'),

    # Product CRUD
    path('products/', views.ArtisanProductListView.as_view(), name='product_list'),
    path('products/add/', views.ProductCreateView.as_view(), name='product_create'),
    path('products/<slug:slug>/edit/', views.ProductUpdateView.as_view(), name='product_edit'),
    path('products/<slug:slug>/delete/', views.ProductDeleteView.as_view(), name='product_delete'),

    # Order management
    path('orders/', views.ArtisanOrderListView.as_view(), name='order_list'),
    path('orders/<str:order_number>/update/', views.ArtisanOrderUpdateView.as_view(), name='order_update'),
]