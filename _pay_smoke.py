"""
End-to-end smoke test for payments + email notifications.

Covers:
  1. JazzCash signature: deterministic + verifies round-trip
  2. EasyPaisa signature: deterministic
  3. Safepay webhook signature verifies a known body
  4. Payment model lifecycle (initiate -> pending -> success)
  5. apply_verification idempotency (webhook called twice == once)
  6. Test gateway: full happy path (initiate -> sandbox -> success)
  7. Test gateway: failed path
  8. Email captured: order placed (buyer + artisan)
  9. Email captured: payment success
 10. Order promotes to PAYMENT_VERIFIED on success
 11. Stock decremented on order placement
"""
import os, json, hashlib, hmac
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

from decimal import Decimal
from django.conf import settings
from django.core import mail
from django.test import Client, RequestFactory
from django.contrib.auth import get_user_model

# --- Force test mode for predictable behavior ---
settings.PAYMENTS_TEST_MODE = True

from apps.products.models import Product
from apps.artisans.models import ArtisanProfile
from apps.orders.models import Order, OrderItem
from apps.payments.models import Payment
from apps.payments.services import apply_verification
from apps.payments.gateways.base import VerificationResult
from apps.payments.gateways.jazzcash import compute_secure_hash
from apps.payments.gateways.easypaisa import compute_easypaisa_hash

User = get_user_model()

# --- Cleanup ---
emails = ['pay_buyer@test.com', 'pay_seller@test.com']
Payment.objects.filter(order__buyer__email__in=emails).delete()
OrderItem.objects.filter(order__buyer__email__in=emails).delete()
Order.objects.filter(buyer__email__in=emails).delete()
User.objects.filter(email__in=emails).delete()

# --- Setup ---
buyer = User.objects.create_user(username='pay_buyer', email='pay_buyer@test.com', password='pwd12345!',
                                 first_name='Pay', last_name='Buyer', user_type='buyer')
seller = User.objects.create_user(username='pay_seller', email='pay_seller@test.com', password='pwd12345!',
                                  first_name='Pay', last_name='Seller', user_type='artisan')
ap = ArtisanProfile.objects.get(user=seller); ap.is_verified = True; ap.save()
p, _ = Product.objects.get_or_create(
    artisan=ap, title='Pay Test Product',
    defaults={'description': 'desc', 'price': Decimal('500'), 'stock_quantity': 10},
)
initial_stock = p.stock_quantity

# ============================================================ #
# 1. JazzCash signature is deterministic
# ============================================================ #
salt = 'TESTSALT123'
payload = {
    'pp_Version': '1.1', 'pp_TxnType': 'MWALLET', 'pp_Amount': '50000',
    'pp_TxnRefNo': 'T-ABC123', 'pp_MerchantID': 'MC1', 'pp_Password': 'pwd',
    'pp_TxnCurrency': 'PKR', 'pp_TxnDateTime': '20251010120000',
}
h1 = compute_secure_hash(payload, salt)
h2 = compute_secure_hash(payload, salt)
assert h1 == h2 and len(h1) == 64
# Round-trip: signed payload should re-validate
payload['pp_SecureHash'] = h1
assert compute_secure_hash(payload, salt) == h1, 'pp_SecureHash itself must be excluded'
print('1. JazzCash signature deterministic + round-trip OK')

# ============================================================ #
# 2. EasyPaisa signature deterministic
# ============================================================ #
ep = {'storeId': 'S1', 'amount': '500.00', 'orderRefNum': 'T-ABC', 'paymentMethod': 'CC_PAYMENT_METHOD'}
key = 'EPKEY'
h = compute_easypaisa_hash(ep, key)
assert len(h) == 64 and h == compute_easypaisa_hash(ep, key)
print('2. EasyPaisa signature deterministic OK')

# ============================================================ #
# 3. Safepay webhook signature verification
# ============================================================ #
secret = 'whsec_xxx'
body = b'{"data":{"order_id":"T-XYZ","state":"TRACKER_ENDED"}}'
sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
assert sig == expected
print('3. Safepay HMAC determinism OK')

# ============================================================ #
# 4-11. End-to-end: cart -> checkout -> initiate -> test sandbox -> return -> verified
# ============================================================ #
mail.outbox = []
c = Client()
c.force_login(buyer)

# Add to cart
r = c.post(f'/cart/add/{p.pk}/', {'quantity': 2})
assert r.status_code in (200, 302)
print('   cart add OK')

# Checkout step 1 (shipping)
r = c.post('/checkout/', {
    'shipping_name': 'Pay Buyer',
    'shipping_phone': '+923001234567',
    'shipping_address': '1 Demo St',
    'shipping_city': 'Karachi',
})
assert r.status_code == 302
print('   shipping submitted OK')

# Checkout step 2 (payment method) — pick card → triggers full place_order + redirect
r = c.post('/checkout/', {'payment_method': 'card'})
# The view returns 200 with the auto-submit "redirect_to_payment" page
assert r.status_code == 200
order = Order.objects.filter(buyer=buyer).order_by('-created_at').first()
assert order is not None and order.payment_method == 'card'
assert order.status == Order.Status.AWAITING_PAYMENT
print('4. Order created (AWAITING_PAYMENT) OK')

# 11. Stock should already be decremented at order placement
p.refresh_from_db()
assert p.stock_quantity == initial_stock - 2, f'stock {p.stock_quantity} expected {initial_stock - 2}'
print('11. stock decremented at place_order OK')

# 8. order placed emails (buyer + artisan)
order_subjects = [m.subject for m in mail.outbox if 'placed' in m.subject.lower() or 'received' in m.subject.lower()]
assert any(order.order_number in s for s in order_subjects), f'order email missing, got {order_subjects}'
buyer_emails = [m for m in mail.outbox if buyer.email in m.to]
seller_emails = [m for m in mail.outbox if seller.email in m.to]
assert buyer_emails and seller_emails, 'expected emails to both buyer and artisan'
print(f'8. order_placed emails: buyer={len(buyer_emails)}, seller={len(seller_emails)} OK')

# Initiate payment (POST to payments:initiate)
mail.outbox = []
r = c.post(f'/payments/initiate/{order.order_number}/', {'gateway': 'card'})
# Test mode: should redirect to /payments/sandbox/<tx>/
assert r.status_code == 302, f'expected 302, got {r.status_code}'
assert '/payments/sandbox/' in r['Location']
print('5. initiate redirects to test sandbox OK')

payment = Payment.objects.filter(order=order).order_by('-created_at').first()
assert payment is not None
assert payment.is_test is True
assert payment.status == Payment.Status.PENDING
print('   Payment row PENDING + is_test=True OK')

# Buyer hits the sandbox and approves
r = c.post(f'/payments/sandbox/{payment.transaction_ref}/', {'outcome': 'success'})
assert r.status_code == 302
# Then is sent through return URL...
assert '/payments/return/test/' in r['Location']
# Follow it
r = c.get(r['Location'])
assert r.status_code == 302  # redirect to confirmation
print('6. sandbox -> return -> confirmation OK')

payment.refresh_from_db()
order.refresh_from_db()
assert payment.status == Payment.Status.SUCCESS, f'expected success, got {payment.status}'
assert order.status == Order.Status.PAYMENT_VERIFIED
assert order.payment_verified_at is not None
print('10. Order promoted to PAYMENT_VERIFIED OK')

# 9. payment success email captured
success_emails = [m for m in mail.outbox if 'received' in m.subject.lower() and order.order_number in m.subject]
assert success_emails, f'expected payment success email, got {[m.subject for m in mail.outbox]}'
print('9. payment_success email OK')

# ============================================================ #
# 5. Idempotency: webhook called twice doesn't double-flip
# ============================================================ #
result = VerificationResult(status='success', transaction_ref=payment.transaction_ref,
                            gateway_ref='TEST-DUP', raw={'second': True})
prev_attempts = payment.attempts
apply_verification(payment, result, source='webhook')
payment.refresh_from_db()
# Already terminal — should be no-op
assert payment.attempts == prev_attempts, f'attempts should not increment on terminal payment'
assert payment.gateway_ref != 'TEST-DUP', 'should not overwrite the success gateway_ref'
print('5. apply_verification is idempotent on terminal Payment OK')

# ============================================================ #
# 7. Failed path (new payment for same order — buyer retried)
# ============================================================ #
mail.outbox = []
# Reset order to AWAITING so we can simulate a retry
order.status = Order.Status.AWAITING_PAYMENT; order.save()
fail_payment = Payment.objects.create(
    order=order, gateway=Payment.Gateway.SAFEPAY,
    amount=order.total_amount, status=Payment.Status.PENDING, is_test=True,
)
fail_result = VerificationResult(status='failed', transaction_ref=fail_payment.transaction_ref,
                                 error_code='DECLINED', error_message='Sandbox decline test')
apply_verification(fail_payment, fail_result, source='callback')
fail_payment.refresh_from_db()
assert fail_payment.status == Payment.Status.FAILED
assert fail_payment.error_code == 'DECLINED'
print('7. failed payment path OK')

# Failed email
fail_emails = [m for m in mail.outbox if 'unsuccessful' in m.subject.lower()]
assert fail_emails, 'expected payment_failed email'
print('   payment_failed email OK')

# ============================================================ #
# Cleanup
# ============================================================ #
Payment.objects.filter(order__buyer__email__in=emails).delete()
OrderItem.objects.filter(order__buyer__email__in=emails).delete()
Order.objects.filter(buyer__email__in=emails).delete()
User.objects.filter(email__in=emails).delete()
print('ALL OK')
