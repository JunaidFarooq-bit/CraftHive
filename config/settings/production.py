"""
CraftHive — Production Settings
"""

from .base import *  # noqa
from decouple import config

DEBUG = False

# ------------------------------------------------------------------ #
#  Database — PostgreSQL
# ------------------------------------------------------------------ #

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME':     config('DB_NAME'),
        'USER':     config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST':     config('DB_HOST', default='localhost'),
        'PORT':     config('DB_PORT', default='5432'),
        'CONN_MAX_AGE': 600,
    }
}

# ------------------------------------------------------------------ #
#  Email — SMTP (e.g. SendGrid)
# ------------------------------------------------------------------ #

EMAIL_BACKEND   = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST      = config('EMAIL_HOST')
EMAIL_PORT      = config('EMAIL_PORT', cast=int, default=587)
EMAIL_HOST_USER = config('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS   = config('EMAIL_USE_TLS', cast=bool, default=True)

# ------------------------------------------------------------------ #
#  File Storage — S3-compatible
# ------------------------------------------------------------------ #

if config('USE_S3', cast=bool, default=False):
    DEFAULT_FILE_STORAGE    = 'storages.backends.s3boto3.S3Boto3Storage'
    AWS_ACCESS_KEY_ID       = config('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY   = config('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = config('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_REGION_NAME      = config('AWS_S3_REGION_NAME', default='ap-south-1')
    AWS_DEFAULT_ACL         = 'private'
    AWS_S3_FILE_OVERWRITE   = False
    MEDIA_URL = f'https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/'

# ------------------------------------------------------------------ #
#  Security Hardening
# ------------------------------------------------------------------ #

SECURE_SSL_REDIRECT         = True
SECURE_HSTS_SECONDS         = 31536000      # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD         = True
SESSION_COOKIE_SECURE       = True
CSRF_COOKIE_SECURE          = True
SECURE_PROXY_SSL_HEADER     = ('HTTP_X_FORWARDED_PROTO', 'https')
ACCOUNT_EMAIL_VERIFICATION  = 'mandatory'