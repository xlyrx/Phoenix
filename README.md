# Phoenix

[![License: MIT](https://img.shields.io/badge/License-MIT-111827.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.0-0C4B33.svg)](https://www.djangoproject.com/)

Phoenix is an open-source, multi-tenant commerce operations platform for small
and growing marketplace sellers. It gives a seller one product workspace and a
foundation for publishing, pricing, inventory, orders, shipping, reporting, and
AI-assisted listing optimization across multiple sales channels.

**Create once. Sell everywhere.**

> [!IMPORTANT]
> Phoenix is early alpha software. The current repository is suitable for local
> development and contributor testing, not production commerce workloads.

## Why Phoenix exists

Marketplace sellers often combine separate tools for product data, SEO, bulk
editing, pricing, inventory, and reporting. Phoenix aims to provide an
extensible, vendor-neutral core that small teams can run, inspect, and improve
without locking their operating data into a closed platform.

Etsy is the first channel. Amazon, eBay, Trendyol, Shopify, WooCommerce, and
other marketplaces can be added through explicit channel adapters.

## Current status

Available today:

- Web signup, login, logout, and automatic workspace creation
- JWT authentication for API clients
- Tenant workspaces, memberships, roles, and tenant isolation
- Seller dashboard with product, channel, analytics, and feedback screens
- Master Product PIM with product images and inventory quantities
- Anthropic-backed listing copy and SEO generation with monthly credit tracking
- Etsy OAuth 2.0 PKCE foundation and draft listing export
- Fourteen-day trial records and a public plan catalog
- In-product feedback capture
- Automated Django test suite

Planned next:

- Production Etsy synchronization, webhooks, and Commercial Access approval
- Order management, inventory ledger, and fulfillment workflows
- Shipping integrations and tracking
- Rule-based pricing and profitability engine
- Stripe checkout and subscription webhooks
- Advanced reporting and background workers
- Additional marketplace adapters

See the [roadmap](docs/roadmap.md) and [one-week beta plan](docs/week-one-beta.md)
for the active scope. Feature requests are welcome, but the alpha milestone is
deliberately focused on an Etsy product-content workflow.

## Local development

Python 3.12 or newer is required.

```bash
git clone <your-fork-url>
cd Phoenix
python3.12 -m venv .venv
.venv/bin/pip install -r requirements/base.txt
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Open `http://127.0.0.1:8000/`, select **Create account**, and create a local
seller workspace. The local SQLite database is intentionally excluded from Git.

Environment variables are documented in [`.env.example`](.env.example).
Django does not automatically load `.env`; export its values in your shell or
configure them in your deployment platform. Never commit real API keys.

AI generation and Etsy connectivity remain disabled until their environment
variables are configured. The rest of the local application works without
external credentials.

## Verification

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test
```

## Core API routes

Tenant-owned API endpoints require JWT authentication and an `X-Tenant-ID`
header containing a tenant UUID, numeric ID, or slug.

```text
POST /api/auth/register/
POST /api/auth/token/
POST /api/auth/token/refresh/
GET  /api/auth/me/

GET/POST /api/tenants/
GET/POST /api/products/
GET/POST /api/product-images/

GET  /api/ai/quota/
POST /api/ai/generate-product-content/

POST /api/channels/etsy/connect/
GET  /api/channels/etsy/callback/
POST /api/channels/etsy/draft-listing/

GET  /api/billing/plans/
GET  /api/billing/subscription/
GET/POST /api/feedback/
```

## Architecture

Phoenix starts as a modular Django monolith. Each application owns a clear
domain boundary so integration workers or high-load services can be extracted
later without operating a microservice fleet prematurely.

```text
apps/
├── accounts    authentication and user identity
├── tenants     workspaces, memberships, and roles
├── products    tenant-isolated master product data
├── ai          content generation and usage quotas
├── channels    marketplace connections and adapters
├── billing     plans, trials, and subscriptions
├── feedback    product feedback loop
└── dashboard   seller-facing web experience
```

The project is operated through three connected tracks:

1. **Technical:** secure, tested product and integration delivery.
2. **Marketing:** clear positioning and beta seller recruitment.
3. **Feedback:** observed usage, interviews, and evidence-based prioritization.

## Contributing and security

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request and
[SECURITY.md](SECURITY.md) before reporting a vulnerability. Community behavior
is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).

Phoenix is released under the [MIT License](LICENSE).
