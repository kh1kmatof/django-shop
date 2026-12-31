<div align="center">

# ShopFlow — Django E-Commerce

My first full-stack backend project — a multilingual tech store built with **Django 6**, **PostgreSQL**, **Google OAuth 2.0**, and a custom **Admin Dashboard**.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6-092E20?style=for-the-badge&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![i18n](https://img.shields.io/badge/UZ%20%7C%20RU%20%7C%20EN-2563EB?style=for-the-badge)

[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://shop-flow-kh1kmatof.vercel.app/)

</div>

---

## About

**ShopFlow** is my first backend & full-stack application, moving beyond frontend-only mock APIs to a real database-driven server architecture deployed on Vercel + Neon Postgres.

## Key Features

- **🔐 Auth & Google OAuth 2.0** — Sign in with email/username or Google (`django-allauth`) with editable signup details and a user `/profile/` page.
- **🛒 Real E-Commerce Flow** — Live search, category/brand/price filters, wishlist, cart, checkout, order history, and product reviews.
- **✉️ Contact & Admin Messaging** — Users can send messages directly to the admin inbox, plus newsletter email subscriptions.
- **📊 Custom Admin Dashboard (`/dashboard/`)** — Staff panel with KPI stats, product CRUD, order status control, inbox messages, and CSV export (plus Jazzmin Django Admin).
- **🌍 3 Languages & Dark/Light UI** — Full `UZ / RU / EN` localization (UI + database products) and a responsive mobile/desktop interface.

## Multi-Stack Shop Series

| Repository | Stack | Architecture |
| :--- | :--- | :--- |
| [`kh1kmatof-shop-vue`](https://github.com/kh1kmatof/kh1kmatof-shop-vue) | Vue 3, Vite, Pinia | Client-side SPA (DummyJSON) |
| [`kh1kmatof-shop-react`](https://github.com/kh1kmatof/kh1kmatof-shop-react) | React, TypeScript, Vite | Client-side SPA (DummyJSON) |
| [`kh1kmatof-shop-next`](https://github.com/kh1kmatof/kh1kmatof-shop-next) | Next.js, TypeScript, Zustand | SSR / Hybrid Frontend |
| **`django-shop` (this repo)** | **Django 6, Postgres, Allauth** | **Full-Stack Backend + Custom Admin** |

## Run Locally

```bash
git clone [https://github.com/kh1kmatof/django-shop.git](https://github.com/kh1kmatof/django-shop.git)
cd django-shop
uv sync                # or: pip install -r requirements.txt
cp .env.example .env   # add your SECRET_KEY & Google OAuth keys
python manage.py migrate
python manage.py seed_shop
python manage.py runserver
