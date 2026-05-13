"""
PaymentGateway abstract base + result dataclasses.

Every concrete adapter implements the same three operations:

* ``initiate(payment, request)`` — produce either a redirect URL the
  buyer's browser should open, or an HTML auto-submit form (used by
  some banks' hosted checkouts that require a POST).
* ``verify_callback(payment, request)`` — handle the user-facing return
  URL that the gateway redirects to after a payment attempt. Verifies
  signature/HMAC and returns whether the payment succeeded.
* ``verify_webhook(request)`` — handle the server-to-server IPN. The
  webhook is the *authoritative* source of truth; the user-facing
  callback can be tampered with or skipped if the buyer closes the tab.
  This method must be idempotent.

The dataclasses are intentionally small and JSON-friendly so they can
be logged or serialized without surprises.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, ClassVar

from django.http import HttpRequest


class GatewayConfigurationError(Exception):
    """Raised when a gateway adapter is missing credentials."""


class GatewaySignatureError(Exception):
    """Raised when a callback / webhook signature does not validate."""


@dataclass
class InitiationResult:
    """
    What the buyer's browser should do next.

    Either ``redirect_url`` is set (HTTP 302) OR ``form_url`` +
    ``form_fields`` are set (auto-submit form).
    """
    kind: str                       # 'redirect' | 'form_post'
    redirect_url: str = ''
    form_url: str = ''
    form_fields: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class VerificationResult:
    """
    Outcome of parsing a callback or webhook.

    ``status`` is one of:
      * 'success'   — payment confirmed
      * 'failed'    — gateway reported failure
      * 'cancelled' — buyer aborted at gateway
      * 'pending'   — gateway hasn't decided yet
    """
    status: str
    transaction_ref: str = ''            # our T-XXXX identifier
    gateway_ref: str = ''                # provider's identifier
    error_code: str = ''
    error_message: str = ''
    raw: dict[str, Any] = field(default_factory=dict)


# ------------------------------------------------------------------ #
#  Abstract base
# ------------------------------------------------------------------ #

class PaymentGateway(ABC):
    """All adapters subclass this and implement the three methods."""

    code:         ClassVar[str]   # matches Payment.Gateway value
    display_name: ClassVar[str]

    @abstractmethod
    def initiate(self, payment, request: HttpRequest) -> InitiationResult: ...

    @abstractmethod
    def verify_callback(self, request: HttpRequest) -> VerificationResult: ...

    @abstractmethod
    def verify_webhook(self, request: HttpRequest) -> VerificationResult: ...
