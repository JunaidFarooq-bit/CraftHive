"""
CraftHive — Base Settings
Shared across all environments. Never import this directly in manage.py.
Use development.py or production.py instead.
"""

from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY')

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='127.0.0.1').split(',')

# ------------------------------------------------------------------ #
#  Application Definition
# ------------------------------------------------------------------ #

DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',      # required by allauth
]

THIRD_PARTY_APPS = [
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'crispy_forms',
    'crispy_bootstrap5',
]

LOCAL_APPS = [
    'apps.core.apps.CoreConfig',
    'apps.accounts.apps.AccountsConfig',
    'apps.artisans.apps.ArtisansConfig',
    'apps.products.apps.ProductsConfig',
    'apps.orders.apps.OrdersConfig',
    'apps.wishlist.apps.WishlistConfig',
    'apps.reviews.apps.ReviewsConfig',
    'apps.payments.apps.PaymentsConfig',
    'apps.notifications.apps.NotificationsConfig',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

SITE_ID = 1

# ------------------------------------------------------------------ #
#  Middleware
# ------------------------------------------------------------------ #

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',        # serve static in prod
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',     # required by allauth
]

ROOT_URLCONF = 'config.urls'

# ------------------------------------------------------------------ #
#  Templates
# ------------------------------------------------------------------ #

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',  # required by allauth
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.orders.context_processors.cart_count',     # cart badge in navbar
                'apps.wishlist.context_processors.wishlist_ids', # heart state + count
                'apps.products.context_processors.navigation_categories',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ------------------------------------------------------------------ #
#  Authentication
# ------------------------------------------------------------------ #

AUTH_USER_MODEL = 'accounts.CustomUser'

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# django-allauth configuration
# Default is 'none' for development convenience; production overrides to 'mandatory'.
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = config('ACCOUNT_EMAIL_VERIFICATION', default='none')
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_USERNAME_REQUIRED = False
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_LOGOUT_ON_GET = False
ACCOUNT_SESSION_REMEMBER = True
ACCOUNT_SIGNUP_FORM_CLASS = 'apps.accounts.forms.CustomSignupForm'

LOGIN_REDIRECT_URL = '/'
ACCOUNT_LOGOUT_REDIRECT_URL = '/'
LOGIN_URL = '/accounts/login/'

# ------------------------------------------------------------------ #
#  Password Validation
# ------------------------------------------------------------------ #

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ------------------------------------------------------------------ #
#  Internationalization
# ------------------------------------------------------------------ #

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Karachi'
USE_I18N = True
USE_TZ = True

# ------------------------------------------------------------------ #
#  Static & Media Files
# ------------------------------------------------------------------ #

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ------------------------------------------------------------------ #
#  Crispy Forms
# ------------------------------------------------------------------ #

CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'

# ------------------------------------------------------------------ #
#  Default Primary Key
# ------------------------------------------------------------------ #

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ------------------------------------------------------------------ #
#  File Upload Validation
# ------------------------------------------------------------------ #

# Max upload size: 5 MB (enforced in forms)
MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5MB

ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']
ALLOWED_PROOF_TYPES  = ['image/jpeg', 'image/png', 'application/pdf']

# ------------------------------------------------------------------ #
#  Session / Cart
# ------------------------------------------------------------------ #

SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7   # 7 days
# TODO: swap to Redis in production:
# SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
# SESSION_CACHE_ALIAS = 'default'

# ------------------------------------------------------------------ #
#  Security Headers (tightened further in production.py)
# ------------------------------------------------------------------ #

X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True

# ------------------------------------------------------------------ #
#  Email (overridden per environment)
# ------------------------------------------------------------------ #

DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='CraftHive <noreply@crafthive.pk>')

# ------------------------------------------------------------------ #
#  Payments
# ------------------------------------------------------------------ #
#
#  When PAYMENTS_TEST_MODE is True, the apps.payments.gateways registry
#  always returns the TestGateway regardless of the buyer's selection.
#  This lets the full checkout flow be exercised end-to-end without
#  real merchant credentials. Set to False in production once you have
#  filled in the credentials below.

PAYMENTS_TEST_MODE = config('PAYMENTS_TEST_MODE', cast=bool, default=True)

# JazzCash (Mobile Wallet hosted form)
JAZZCASH_MERCHANT_ID    = config('JAZZCASH_MERCHANT_ID',    default='')
JAZZCASH_PASSWORD       = config('JAZZCASH_PASSWORD',       default='')
JAZZCASH_INTEGRITY_SALT = config('JAZZCASH_INTEGRITY_SALT', default='')
JAZZCASH_BASE_URL       = config(
    'JAZZCASH_BASE_URL',
    default='https://sandbox.jazzcash.com.pk/CustomerPortal/transactionmanagement/merchantform/',
)

# EasyPaisa (Easypay hosted checkout)
EASYPAISA_STORE_ID = config('EASYPAISA_STORE_ID', default='')
EASYPAISA_HASH_KEY = config('EASYPAISA_HASH_KEY', default='')
EASYPAISA_BASE_URL = config(
    'EASYPAISA_BASE_URL',
    default='https://easypay.easypaisa.com.pk/easypay/Index.jsf',
)

# Safepay (Card aggregator — REST + signed webhook)
SAFEPAY_API_KEY        = config('SAFEPAY_API_KEY',        default='')
SAFEPAY_API_SECRET     = config('SAFEPAY_API_SECRET',     default='')
SAFEPAY_WEBHOOK_SECRET = config('SAFEPAY_WEBHOOK_SECRET', default='')
SAFEPAY_BASE_URL       = config('SAFEPAY_BASE_URL', default='https://sandbox.api.getsafepay.com')