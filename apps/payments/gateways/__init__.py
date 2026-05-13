"""
Gateway registry — picks the right adapter for a given gateway code.
Imports are lazy so an adapter without configured credentials does not
crash the rest of the app.
"""
from __future__ import annotations

from django.conf import settings

from .base import GatewayConfigurationError, PaymentGateway


def get_gateway(code: str) -> PaymentGateway:
    """
    Return an instantiated ``PaymentGateway`` for ``code``.

    When ``settings.PAYMENTS_TEST_MODE`` is True the test gateway is
    returned regardless of ``code`` — this lets the buyer demo the full
    flow against any "method" without real credentials.
    """
    if getattr(settings, 'PAYMENTS_TEST_MODE', True):
        from .test import TestGateway
        return TestGateway()

    if code == 'jazzcash':
        from .jazzcash import JazzCashGateway
        return JazzCashGateway()
    if code == 'easypaisa':
        from .easypaisa import EasyPaisaGateway
        return EasyPaisaGateway()
    if code == 'safepay':
        from .safepay import SafepayGateway
        return SafepayGateway()

    raise GatewayConfigurationError(f'Unknown payment gateway: {code!r}')


__all__ = ['get_gateway', 'PaymentGateway', 'GatewayConfigurationError']
