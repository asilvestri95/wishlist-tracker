# Wishlist Tracker

A personal wishlist tracker for birthdays, Christmas, and other gift occasions. Built with Django + HTMX + Tailwind, designed in the spirit of **VS Code** (dark theme, activity bar, sidebar of lists) and **Monarch Money** (clean cards, soft accents, color-coded chips).

## Features

- **Multiple lists per user**, grouped by occasion (Birthday, Christmas, Anniversary, Other) with optional event date.
- **Rich items** tracking name, store, price, priority (Low/Medium/High), notes, URL, status (Wanted/Purchased/Received), and a category dropdown — the **size** field appears automatically when the category is Clothing.
- **External-list pills** to link out to Amazon wishlists or anywhere else.
- **Surprise mode** (per-list toggle): when a gifter marks an item as Purchased, the list's owner keeps seeing it as Wanted until the event date passes.
- **Three ways to share**:
  - **Invite by email** — collaborator gets a unique invite link; on accept, they become a Viewer or Editor.
  - **Tokenized share links** — generate a shareable link with a baked-in role; revoke any time.
  - **Public read-only** toggle — turns on a stable public URL that anyone (no login) can view.
- **HTMX-first UI** — add/edit/delete/status-cycle items without page reloads.

## Stack

- **Django 5** + **django-allauth** (email + password)
- **HTMX** + **Tailwind CSS** (Play CDN — no npm build step)
- **Postgres 16**
- **Docker Compose** for self-hosting

## Quickstart

Prerequisite: Docker + Docker Compose.

```bash
# 1. Configure environment
cp .env.example .env
# Edit .env: set SECRET_KEY to a long random string. The defaults work for local dev.

# 2. Generate migrations (first run only)
docker compose run --rm web python manage.py makemigrations accounts wishlists

# 3. Start the stack
docker compose up --build

# 4. (In a separate terminal) Create your superuser
docker compose exec web python manage.py createsuperuser
```

Open <http://localhost:8000>. Sign up at `/accounts/signup/` and start creating lists.

## Smoke test

1. Sign up two users in two different browsers (e.g., Chrome + Firefox).
2. **User A** creates a list "Christmas 2026" with an event date and surprise mode on.
3. Add items — switch the category to **Clothing** and watch the **Size** field appear.
4. Add an **External list** pill (e.g., your Amazon wishlist URL).
5. Open the share modal:
   - **Invite User B** as Editor by email — copy the `/invite/<token>/` URL from the console email backend and visit it as User B.
   - **Generate a viewer share link** — open it in an incognito window; login is prompted, then viewer access is granted.
   - **Toggle the list Public** — open `/public/<slug>` in incognito; the read-only view renders with no chrome.
6. As **User B**, mark an item as **Purchased** by clicking its status pill.
7. As **User A**, reload the list — the item still shows **Wanted** (surprise mode). Set the event date to yesterday in Settings, reload — now you see **Purchased**.

## Tests

```bash
docker compose run --rm -e USE_SQLITE=true web pytest
```

The test suite covers:
- Models (slug generation, token uniqueness, priority ordering, surprise-mode masking logic)
- Permissions (owner / editor / viewer / public / no-access matrix; share-link revocation; collaborator acceptance)
- Views (dashboard redirect, public 404 when toggled off, surprise-mode end-to-end, status cycling, role-gated item creation)

## Layout

```
config/                Django project (settings, urls, wsgi)
accounts/              Custom email-based User model + admin
wishlists/             Core app — models, permissions, forms, views, urls, context_processor
  templates/wishlists/
    dashboard.html, list_detail.html, list_form.html, public_list.html
    partials/          HTMX fragments — _item_row, _item_form, _share_panel, etc.
templates/             Project-level templates — base.html, shell.html, account/*
tests/                 pytest-django tests
Dockerfile, docker-compose.yml, .env.example, pyproject.toml, manage.py
```

## Production notes

- Set `DEBUG=False`, a strong `SECRET_KEY`, and the appropriate `ALLOWED_HOSTS` / `SITE_URL` in `.env`.
- Configure `EMAIL_BACKEND` to a real SMTP provider so invite emails actually send (the default is the console backend).
- Put a TLS-terminating reverse proxy (Caddy, nginx, Traefik) in front of the `web` container on port 8000.
- The Tailwind Play CDN is fine for self-hosted/personal use; for a heavier deployment, swap to a built `django-tailwind` pipeline.
