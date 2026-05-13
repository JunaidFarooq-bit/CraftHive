"""
CraftHive — Development Settings
Run with: python manage.py runserver --settings=config.settings.development
Or set DJANGO_SETTINGS_MODULE=config.settings.development in your .env
"""

from .base import *  # noqa

DEBUG = True

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Console email — printed to terminal, no SMTP needed
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Allow all hosts locally
ALLOWED_HOSTS = ['*']

# django-debug-toolbar (optional, install requirements/development.txt)
try:
    import debug_toolbar  # noqa
    INSTALLED_APPS += ['debug_toolbar']
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
    INTERNAL_IPS = ['127.0.0.1']
except ImportError:
    pass

# Weaker security settings are fine for local dev
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False