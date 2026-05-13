from django.urls import path

from . import views

app_name = 'payments'

urlpatterns = [
    path('initiate/<str:order_number>/', views.InitiatePaymentView.as_view(), name='initiate'),
    path('return/<str:gateway_code>/',   views.PaymentReturnView.as_view(),   name='return'),
    path('webhook/<str:gateway_code>/',  views.PaymentWebhookView.as_view(),  name='webhook'),
    path('sandbox/<str:transaction_ref>/', views.TestCheckoutView.as_view(),  name='test_checkout'),
]
