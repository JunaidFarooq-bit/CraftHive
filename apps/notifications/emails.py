"""
Email helpers — render HTML + plain-text templates from a single context
and send via the configured EMAIL_BACKEND.

Failures are caught and logged so a flaky SMTP server cannot break a
business transaction (e.g. order placement).
"""
from __future__ import annotations

import logging
from typing import Iterable, Mapping, Sequence

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def send_templated_mail(
    template_base: str,
    subject: str,
    recipients: Sequence[str],
    context: Mapping[str, object] | None = None,
    *,
    from_email: str | None = None,
    fail_silently: bool = True,
) -> bool:
    """
    Render ``emails/{template_base}.html`` and ``emails/{template_base}.txt``
    and send a multipart email. Returns ``True`` on success, ``False`` on
    failure (when ``fail_silently=True``).

    The plain-text body is mandatory — most spam filters score it heavily.
    """
    recipients = [r for r in recipients if r]
    if not recipients:
        return False

    ctx = dict(context or {})
    ctx.setdefault('site_name', 'CraftHive')

    try:
        text_body = render_to_string(f'emails/{template_base}.txt', ctx)
        html_body = render_to_string(f'emails/{template_base}.html', ctx)
    except Exception:
        logger.exception('Failed to render email template %s', template_base)
        if fail_silently:
            return False
        raise

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=from_email or getattr(settings, 'DEFAULT_FROM_EMAIL', None),
        to=list(recipients),
    )
    msg.attach_alternative(html_body, 'text/html')

    try:
        msg.send(fail_silently=fail_silently)
        return True
    except Exception:
        logger.exception('Failed to send email %s to %s', template_base, recipients)
        if fail_silently:
            return False
        raise


def artisan_emails_for_order(order) -> Iterable[str]:
    """Distinct seller emails for every product in an order."""
    seen: set[str] = set()
    for item in order.items.select_related('product__artisan__user'):
        email = item.product.artisan.user.email
        if email and email not in seen:
            seen.add(email)
            yield email
