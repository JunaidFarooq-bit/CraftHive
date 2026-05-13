# CraftHive

A Django-based e-commerce marketplace connecting local Pakistani artisans with buyers. Artisans can list handcrafted products, manage orders, and receive payments through popular Pakistani payment gateways.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Environment Variables](#environment-variables)
  - [Running the Development Server](#running-the-development-server)
- [Apps Overview](#apps-overview)
- [Payment Gateways](#payment-gateways)
- [Configuration](#configuration)
- [Deployment](#deployment)

---

## Features

- **Dual user roles** — Artisan and Buyer accounts with role-specific dashboards
- **Artisan onboarding** — Store profiles with CNIC-based admin verification
- **Product catalog** — Categories, subcategories, search, filtering, sorting, and pagination
- **Shopping cart** — Session-based cart with real-time stock validation and oversell protection
- **Order lifecycle** — Full status flow: Pending → Awaiting Payment → Payment Verified → Processing → Shipped → Delivered → Cancelled
- **Payment integrations** — JazzCash, EasyPaisa, and Safepay (card) with a sandbox test mode
- **Wishlist** — Authenticated wishlist with context-processor-powered heart state on all pages
- **Purchase-verified reviews** — Star ratings only unlocked after a delivered order; one review per buyer per product
- **Notifications app** — Scaffolded for future email/in-app alerts
- **Image optimization** — Uploaded images are auto-resized (1200×1200 for products, 600×600 for avatars) via Pillow
- **Security** — CSRF, XSS, clickjacking headers; rate limiting; open-redirect protection; obscured admin URL

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | Django 5.0 |
| Authentication | django-allauth 0.63 (email-only login) |
| Forms | django-crispy-forms + crispy-bootstrap5 |
| Frontend | Bootstrap 5, Bootstrap Icons |
| Image processing | Pillow |
| Static files | WhiteNoise |
| Database (dev) | SQLite |
| Database (prod) | PostgreSQL (psycopg2) |
| File storage (prod) | AWS S3 via django-storages |
| App server | Gunicorn |
| Config management | python-decouple |
| Rate limiting | django-ratelimit |

---

## Project Structure

```
crafthive/
├── apps/
│   ├── accounts/        # CustomUser model, signup form, profile
│   ├── artisans/        # ArtisanProfile, store page, dashboard
│   ├── core/            # Shared mixins and utilities
│   ├── notifications/   # Notification scaffolding
│   ├── orders/          # Cart, checkout, order management
│   ├── payments/        # Payment models, gateway integrations
│   ├── products/        # Product & Category models, search/filter views
│   ├── reviews/         # Purchase-verified star reviews
│   └── wishlist/        # Wishlist toggle, list, context processor
├── config/
│   ├── settings/
│   │   ├── base.py      # Shared settings
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── templates/           # All HTML templates
├── static/              # CSS, JS, images
├── media/               # User-uploaded files (dev only)
├── manage.py
└── .env.example
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- pip

### Installation

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd crafthive
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements/development.txt
   ```

4. **Set up environment variables**

   ```bash
   copy .env.example .env   # Windows
   cp .env.example .env     # macOS / Linux
   ```

   Edit `.env` and fill in the required values (see [Environment Variables](#environment-variables)).

5. **Apply migrations**

   ```bash
   python manage.py migrate
   ```

6. **Create a superuser**

   ```bash
   python manage.py createsuperuser
   ```

7. **Collect static files** *(optional for development)*

   ```bash
   python manage.py collectstatic
   ```

### Environment Variables

Copy `.env.example` to `.env`. The table below describes every variable:

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Django secret key (50+ random characters) |
| `DEBUG` | Yes | `True` for development, `False` for production |
| `ALLOWED_HOSTS` | Yes | Comma-separated list of allowed hostnames |
| `ADMIN_URL` | No | Custom path for the Django admin (default: `admin/`) |
| `DEFAULT_FROM_EMAIL` | No | Sender address for outgoing emails |
| `ACCOUNT_EMAIL_VERIFICATION` | No | `none` (dev) or `mandatory` (prod) |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | Prod only | PostgreSQL connection details |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Prod only | SMTP credentials |
| `USE_S3` | No | `True` to serve media from S3 |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_STORAGE_BUCKET_NAME` | S3 only | AWS credentials |
| `PAYMENTS_TEST_MODE` | No | `True` routes all payments through the sandbox TestGateway |
| `JAZZCASH_MERCHANT_ID` / `JAZZCASH_PASSWORD` / `JAZZCASH_INTEGRITY_SALT` | Prod only | JazzCash merchant credentials |
| `EASYPAISA_STORE_ID` / `EASYPAISA_HASH_KEY` | Prod only | EasyPaisa store credentials |
| `SAFEPAY_API_KEY` / `SAFEPAY_API_SECRET` / `SAFEPAY_WEBHOOK_SECRET` | Prod only | Safepay card gateway credentials |

> **Never commit `.env` to version control.**

### Running the Development Server

```bash
python manage.py runserver
```

The app will be available at `http://127.0.0.1:8000/`.

---

## Apps Overview

| App | Responsibility |
|---|---|
| `accounts` | `CustomUser` (email login, user_type: artisan/buyer), profile page, Pakistani phone validation |
| `artisans` | `ArtisanProfile` (store name, bio, CNIC, avatar), store page, artisan dashboard, order status management |
| `core` | Shared mixins (ArtisanRequiredMixin, BuyerRequiredMixin, etc.) |
| `products` | `Product`, `Category` (self-referential), search/filter/sort, image auto-resize |
| `orders` | Session cart, atomic checkout with stock locking, order history, `CH-XXXXXXXX` order numbers |
| `payments` | `Payment` model, gateway registry, proof upload, admin verification flow |
| `wishlist` | `WishlistItem`, toggle/remove/list views, context processor, template tag |
| `reviews` | `Review` (buyer, product, rating 1-5), purchase-verified gate, star template tag |
| `notifications` | Scaffolded — future email/in-app notification support |

---

## Payment Gateways

CraftHive integrates three Pakistani payment methods via a registry pattern in `apps/payments/gateways/`:

- **JazzCash** — Mobile wallet hosted form
- **EasyPaisa** — Easypay hosted checkout
- **Safepay** — Card aggregator (REST + signed webhook)

When `PAYMENTS_TEST_MODE=True` (default for development), all gateway selections route to the internal `TestGateway`, allowing the full checkout flow to be tested without real merchant credentials.

---

## Configuration

### Settings split

| File | Purpose |
|---|---|
| `config/settings/base.py` | Shared across all environments |
| `config/settings/development.py` | SQLite, debug toolbar, relaxed email verification |
| `config/settings/production.py` | PostgreSQL, S3, HTTPS security headers, mandatory email verification |

Select the environment via the `DJANGO_SETTINGS_MODULE` environment variable or by pointing `manage.py` to the desired module.

### Image uploads

- Product images are capped at **1200×1200 px**, re-encoded as JPEG at quality 85.
- Artisan avatars are capped at **600×600 px**.
- Maximum upload size: **5 MB**.
- Accepted formats: JPEG, PNG, WebP (PDF additionally accepted for payment proofs).

---

## Deployment

1. Set `DEBUG=False` and configure `ALLOWED_HOSTS` in `.env`.
2. Switch to `requirements/production.txt`.
3. Set `DATABASE_URL` / `DB_*` variables to point at a PostgreSQL instance.
4. Configure SMTP credentials for transactional email.
5. Set `USE_S3=True` and provide AWS credentials for media file storage.
6. Run `python manage.py collectstatic`.
7. Serve with Gunicorn behind a reverse proxy (e.g. Nginx).
8. Set `PAYMENTS_TEST_MODE=False` and fill in merchant credentials once ready for live payments.
