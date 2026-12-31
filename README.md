# ShopFlow — Full-Stack Django E-Commerce Platform

Modern multilingual tech e-commerce platform built with **Django 6**, **SQLite / Postgres**, **Modeltranslation (UZ / RU / EN)**, **Google OAuth 2.0**, and a custom **Admin Dashboard (`/dashboard/`)**.

Part of my multi-stack e-commerce portfolio series:

| Repository | Stack | Architecture |
| :--- | :--- | :--- |
| **[kh1kmatof-shop-vue](https://github.com/kh1kmatof/kh1kmatof-shop-vue)** | Vue 3, Pinia, Vite, vue-i18n | Client-side SPA (DummyJSON API) |
| **[kh1kmatof-shop-next](https://github.com/kh1kmatof/kh1kmatof-shop-next)** | Next.js App Router, TypeScript, Zustand | SSR / Hybrid Storefront |
| **[kh1kmatof-shop-react](https://github.com/kh1kmatof/kh1kmatof-shop-react)** | React, TypeScript, Vite, React Router | Client-side SPA |
| **ShopFlow (this repo)** | **Django 6, SQLite, Allauth, Jazzmin** | **Full-Stack Server-Rendered + Custom Admin** |

---

## Key Features

- **Responsive storefront** — Light and dark themes, a bottom navigation bar on phones, and one self-hosted typeface (Golos Text) that covers Latin and Cyrillic.
- **Complete E-Commerce Flow** — Live AJAX search (`/api/search/`), category/brand/price/stock filtering, dynamic product details (`/products/<id>/`), wishlist, a cart page (`/cart/`) with − 1 + steppers on every product, checkout, order history (`/orders/`), and customer star reviews.
- **Custom Admin Dashboard (`/dashboard/`)** — Dedicated staff panel with 6 KPI metrics (Products, Orders, New Orders, Subscribers, Unread Messages, Revenue), full CRUD for multilingual products, order status management, inbox messages, reviews, activity logs, and CSV subscriber export.
- **Full 3-Language Localization (`UZ / RU / EN`)** — Both UI strings (`django.po` / `django.mo`) and database products (`django-modeltranslation`).
- **Customer accounts** — Only signed-in customers can use the cart. The profile page (`/profile/`) holds name, email, phone, delivery address and password.
- **Authentication & Google OAuth 2.0** — Email/username login, registration, plus Google Sign-In via `django-allauth` with editable profile confirmation.
- **Ready-to-Use Seed Catalog** — Comes pre-loaded with 12 multilingual tech products (Smartphones, Laptops, Smartwatches, Audio, Accessories) and `python manage.py seed_shop`.

---

## Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/kh1kmatof/django-shop.git
   cd django-shop
   ```

2. **Install dependencies** (using `uv` or `pip`)
   ```bash
   uv sync
   # or: pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` and add your Google OAuth & SMTP keys:
   ```bash
   cp .env.example .env
   ```

4. **Run migrations & start the server**
   ```bash
   python manage.py migrate
   python manage.py seed_shop
   python manage.py runserver
   ```

- **Storefront:** `http://127.0.0.1:8000/`
- **Custom Admin Dashboard:** `http://127.0.0.1:8000/dashboard/`
- **Django Admin (Jazzmin):** `http://127.0.0.1:8000/boshqaruv/`

---

## Project Structure

```text
django_shop/
├── config/                  # Django settings, root URLs, WSGI/ASGI
├── shop/                    # Core e-commerce app
│   ├── models.py            # Product, Order, OrderItem, Review, Wishlist, Contact, ActivityLog
│   ├── views.py             # Storefront, AJAX cart/wishlist/search, checkout, auth
│   ├── dashboard_views.py   # Custom /dashboard/ staff control panel
│   ├── storage.py           # Keeps uploaded images in the database on Vercel
│   ├── forms.py             # Custom Google signup & dashboard product forms
│   ├── translation.py       # 3-language modeltranslation config
│   └── management/commands/ # seed_shop management command
├── templates/               # Storefront & custom dashboard HTML templates
├── static/assets/           # CSS, JS, fonts, photo credits
├── media/products/          # Product imagery
├── build.py                 # Runs on every Vercel deploy: migrate, first seed, first admin
├── locale/                  # Compiled RU & EN gettext translations (.po / .mo)
├── .env.example             # Safe environment template
└── pyproject.toml           # Project dependencies
```

---

## Deploying to Vercel

Vercel detects Django by itself, so no `vercel.json` is needed. The disk there is read-only, so the site uses Postgres instead of SQLite.

1. Push the repository to GitHub, then import it at [vercel.com/new](https://vercel.com/new).
2. In the project's **Storage** tab connect a Postgres database (for example Neon). This sets `DATABASE_URL`.
3. In **Settings → Environment Variables** add:

   | Name | Value |
   | :--- | :--- |
   | `SECRET_KEY` | a new random key (command below) |
   | `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD` | login for the first administrator |
   | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | for Google sign-in |
   | `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | for newsletter emails |
   | `ALLOWED_HOSTS` | only for your own domain, e.g. `shop.example.com` |

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
   ```
4. Deploy. The first deploy stops with a clear message if the database or `SECRET_KEY` is missing: add it and press **Redeploy**.
5. In Google Cloud Console add `https://YOUR-SITE.vercel.app/accounts/google/login/callback/` to the authorised redirect URIs.

Every deploy runs `build.py`: migrations, the 12 demo products if the shop is empty, and the administrator if it does not exist yet. Prices and products edited in the dashboard are never overwritten. Images uploaded from the dashboard are stored in the database; keep each one under 4 MB, the request limit on Vercel.

---

## Credits

Product photos come from Wikimedia Commons; authors and licences are listed in [static/assets/photo-credits.txt](static/assets/photo-credits.txt). Icons: [Lucide](https://lucide.dev) (ISC). Font: Golos Text (SIL OFL 1.1).

---

Built by **[kh1kmatof](https://github.com/kh1kmatof)**.
