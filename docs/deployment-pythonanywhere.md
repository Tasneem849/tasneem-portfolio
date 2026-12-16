# Deploying to PythonAnywhere

This project uses Django's WSGI application. PythonAnywhere runs it through the WSGI file linked from the Web tab; it does not use the project's `myportfolio/wsgi.py` as the Web tab configuration. Follow PythonAnywhere's [existing Django project guide](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) and choose **Manual Configuration**.

Before choosing the free plan, review PythonAnywhere's [current free-account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/). Its published limits are **512 MiB of disk**, **one web app with one web worker**, and a **one-month web-app expiry**. Confirm the limits and expiry/renewal details shown for your own account before relying on it for an always-available site. Budget disk for the project, virtual environment, collected static files, SQLite database, and logs; Cloudinary-backed uploads keep profile and project media off the account's local disk.

Django 6.1 requires Python 3.12 or newer. PythonAnywhere currently offers Python 3.13 on its newer `innit` system image, so choose Python 3.13 for both the virtual environment and Web app. Older `haggis` system images do not offer a compatible version; upgrade the account's system image first if needed. See [PythonAnywhere's Python version list](https://help.pythonanywhere.com/pages/PythonVersions/) and [Django's compatibility table](https://docs.djangoproject.com/en/6.1/releases/6.1/#python-compatibility).

## 1. Upload the project and install dependencies

Upload or clone the current project into your home directory. In a PythonAnywhere Bash console, create and activate a Python 3.13 virtual environment, then install requirements:

```bash
mkvirtualenv --python=/usr/bin/python3.13 portfolio-venv
workon portfolio-venv
cd ~/portfolio
pip install -r requirements.txt
```

Use the path where you placed the folder containing `manage.py` in place of `~/portfolio`.

## 2. Configure the Web app and WSGI file

In the Web tab, create a **Manual Configuration** app using Python 3.13. Set its virtual environment and source/working directory. Edit the WSGI file linked from that page; replace its contents with this and substitute your PythonAnywhere username and project path:

```python
import os
import sys
from dotenv import load_dotenv

project_home = "/home/PA_USERNAME/portfolio"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

load_dotenv(os.path.join(project_home, ".env"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myportfolio.settings")

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Create a private `.env` file in the project root using [`.env.example`](../.env.example) as a guide. `settings.py` also loads this file for management commands. Set `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS=PA_USERNAME.pythonanywhere.com`, `HTTPS_ONLY=True`, `TRUST_X_FORWARDED_PROTO=False`, and `RATELIMIT_TRUSTED_PROXY_COUNT=1`. Production requires the proxy count to be set explicitly; `1` is the expected PythonAnywhere configuration after verifying the forwarded-address chain. Add your real domain to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` if you use one. The app refuses to start in production with a missing or `django-insecure-` development secret, or with `HTTPS_ONLY=False`. Never upload `.env` to a public repository.

Once the site loads over HTTPS, enable **Force HTTPS** in the Web tab. PythonAnywhere provides the original HTTPS scheme through WSGI, so the app should not trust `X-Forwarded-Proto` there. The project enables secure cookies and its conservative one-hour HSTS policy when `HTTPS_ONLY=True`.

See [Operations](operations.md) for proxy/IP handling, SMTP configuration and diagnostics, Cloudinary media, and other production security settings.

## 3. Choose a database

PythonAnywhere provides SQLite to all accounts, but its documentation does not recommend SQLite for production because of filesystem performance. MySQL is available on paid accounts and some older free accounts; this project currently supports SQLite and PostgreSQL URLs, not MySQL. PythonAnywhere-hosted PostgreSQL is a paid add-on. If you use it, create an application database and user, then set `DATABASE_URL` using the hostname, port, database, username, and password from PythonAnywhere. Django 6.1 requires PostgreSQL 15 or newer and psycopg 3.1.12 or newer; the psycopg binary package is in `requirements.txt`.

With no `DATABASE_URL`, the app uses `db.sqlite3` in the project folder. If using SQLite and retaining local portfolio data, transfer the existing database file securely to that path. If switching to PostgreSQL, migrations create the schema but do not copy the SQLite profile, projects, experience, or contact messages; export/import records you want to keep. Sync uploaded files separately.

## 4. Apply migrations and collect static files

In a Bash console with the virtual environment active, run:

```bash
cd ~/portfolio
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

In the Web tab's **Static Files** section, map URL `/static/` to the absolute path `/home/PA_USERNAME/portfolio/staticfiles`. Reload the Web app after changing the mapping. Uploaded photos, CVs, and project media use Cloudinary; do not add a PythonAnywhere `/media/` mapping for them. See PythonAnywhere's [Django static files instructions](https://help.pythonanywhere.com/pages/DjangoStaticFiles/).

Run `python manage.py sync_media_to_cloudinary` from a machine where the original files under `MEDIA_ROOT` exist. For this project, that is usually your development machine. On a free PythonAnywhere account, Cloudinary API access may depend on the outbound allowlist; free accounts are restricted to allowlisted sites, while paid accounts have unrestricted outbound internet. If admin uploads fail from PythonAnywhere, sync the files from your development machine or ask PythonAnywhere to allowlist Cloudinary's API host. For PDF delivery, enable the relevant Cloudinary Security setting as described in [Operations](operations.md#profile-image-cvs-and-cloudinary).

The local media folder is ignored by Git. After applying migrations, re-upload the QA CV in Admin if you still need it: the old predictable Cloudinary object was removed, and the migration clears its old file reference. New QA CV uploads use a random storage name. Do not commit uploaded CVs, profile images, API credentials, database files, virtual environments, or generated test reports.
