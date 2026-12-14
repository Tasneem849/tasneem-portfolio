# Tasneem Mohamed Kamal — Portfolio

A Django portfolio for full-stack development and software quality work. Projects, featured status, galleries, videos, demo links, and demo access details are managed in Django Admin.

## Run locally

1. Create and activate a virtual environment.

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Install the application dependencies.

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root. For a local-only setup:

   ```dotenv
   SECRET_KEY=replace-with-a-random-development-secret
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost
   EMAIL_HOST_USER=your.email@gmail.com
   EMAIL_HOST_PASSWORD=your-16-character-gmail-app-password
   EMAIL_TIMEOUT=10
   # Optional for local uploads; use a private development Cloudinary account.
   CLOUDINARY_URL=cloudinary://api-key:api-secret@cloud-name
   CONTACT_FORM_RATE_LIMIT=5/h
   RATELIMIT_TRUSTED_PROXY_COUNT=1
   ```

   `CLOUDINARY_URL` is only needed for Cloudinary-backed uploaded profile and project media. Do not commit real credentials or `.env` files.

   The contact form sends notifications through Gmail SMTP by default. Set `EMAIL_HOST_USER` to the Gmail address and `EMAIL_HOST_PASSWORD` to a Google App Password, not your normal account password. Google requires 2-Step Verification to create an App Password; see [Google's App Password help](https://support.google.com/accounts/answer/185833). If Gmail credentials are missing or rejected, the message is still saved, the visitor sees a success confirmation, and the notification error is logged for the site owner.

4. Apply migrations and create the admin account.

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   ```

5. Run the app and open the portfolio or admin dashboard.

   ```powershell
   python manage.py runserver
   ```

   - Portfolio: http://127.0.0.1:8000/
   - Projects: http://127.0.0.1:8000/projects/
   - Admin: http://127.0.0.1:8000/admin/

## Manage projects

In **Admin → Projects**, edit a project to control its featured status and display order. The featured flag is stored on each project and can also be changed directly from the project list. Featured projects appear on the homepage; all projects appear on the projects page.

Each project supports a full description, technology stack, GitHub link, live link, optional demo credentials, a cover image, a gallery of uploaded or public images, and a featured video plus additional video entries. YouTube, Vimeo, Loom, and Google Drive video links are embedded on the project detail page. For Drive videos, set **General access** to **Anyone with the link** and **Viewer**, then paste the normal Drive share link in Admin; the site converts it to Drive's preview player URL. Restricted files cannot play for public visitors. Other video URLs appear as safe links. Keep demo credentials limited to accounts intentionally created for public portfolio use.

Use **Admin → Projects → project → Project images** to upload a file or paste a public image URL. Gallery URLs should be stable, public HTTPS image links. Project images uploaded as files use the configured media storage (Cloudinary in production).

## Manage homepage content

After applying migrations, use **Admin → Profiles** to edit the professional title, homepage greeting, headline, introduction, About copy, and the Skills and Experience section headings. The professional title is reused in the homepage, browser titles, and social link previews. The existing Profile record is a singleton, so edit that record instead of adding another.

Use **Admin → About highlights**, **Skill groups**, **Experiences**, and **Education** to add or edit the cards and entries shown on the homepage. The `Order` field controls display order; smaller numbers appear first. The current homepage content is seeded by the migration so the site keeps its existing content when you update the database.

## Profile photo and CV files

The **General CV (public)** Profile field is the single resume download shown on the homepage; keep the full-stack CV there. The optional **QA CV (admin only)** field is retained for tailored applications and is not linked on the public site.

The profile photo and both CVs use Cloudinary in production. If those files already exist locally under `media/`, run the sync command from the machine or environment that has those files, after configuring `CLOUDINARY_URL`:

```bash
python manage.py sync_media_to_cloudinary
```

This uploads files while preserving their names, so the existing Profile file fields continue to resolve. On Cloudinary Free, public PDF delivery is blocked by default. In the Cloudinary Console, open the correct product environment's **Security** settings and enable **Allow delivery of PDF and ZIP files** before expecting the CV links to work. This setting permits public delivery of those formats for the product environment. If a PDF URL was requested before enabling it, Cloudinary notes that the blocked response may be cached; wait for expiry or invalidate the cached asset. See [Cloudinary's PDF delivery settings](https://cloudinary.com/documentation/image_delivery_options#pdf_delivery).

## Contact form and proxy setup

The contact form accepts up to five valid submissions per IP address per hour by default; invalid form entries do not consume the allowance. Change `CONTACT_FORM_RATE_LIMIT` (for example, `3/h` or `10/m`) to adjust the limit. Rate-limit counters use Django's default cache.

Behind a reverse proxy, the limiter reads the visitor address from `X-Forwarded-For`. Set `RATELIMIT_TRUSTED_PROXY_COUNT` to the number of trusted proxies that append their connecting peer's address to that header; it defaults to `1`. The proxy must remove or safely append to any incoming `X-Forwarded-For` value, and the application should only receive traffic through those trusted proxies. If the header is missing, too short for the configured hop count, or contains an invalid selected address, the app falls back to `REMOTE_ADDR`. PythonAnywhere supplies the client address in this header; keep the default hop count unless its request metadata shows a different chain.

For one-process local development the app uses local-memory cache. For production with multiple workers or instances, set `REDIS_URL` to a shared Redis service; local-memory counters are separate for each worker. The Python Redis client is included in `requirements.txt`.

For proxies that overwrite `X-Forwarded-Proto`, the app trusts that header by default. Set `TRUST_X_FORWARDED_PROTO=False` only when your host supplies HTTPS through WSGI instead. PythonAnywhere does this: set that variable to `False`, then enable **Force HTTPS** in its Web tab. Configure `ALLOWED_HOSTS` and, if needed, `CSRF_TRUSTED_ORIGINS` as comma-separated host names and full origins. PythonAnywhere staff guidance says its HTTPS setting handles the redirect and does not require Django to trust a forwarded-protocol header.

Django Admin login attempts are limited to five failures per client IP in a 30-minute window by django-axes. The lockout applies to `/admin/`; successful authentication resets the failure count. The same trusted proxy IP handling used by the contact limiter is configured for this protection.

The contact message is limited to 5,000 characters. The profile's two CV upload fields accept PDF files only and validate both the filename extension and the PDF file header.

When `DEBUG=False`, HTTPS-only protections are enabled by default: HTTPS redirects, secure session and CSRF cookies, and one hour of HSTS. This assumes the site is behind a correctly configured HTTPS proxy. `HTTPS_ONLY=True` or `HTTPS_ONLY=False` can explicitly override the default; for local HTTP development, keep `DEBUG=True`.

With the conservative one-hour HSTS policy, `check --deploy` can still report `security.W005` and `security.W021`, which ask to extend HSTS to subdomains and opt into browser preload. Enable those only after confirming every subdomain is HTTPS-only and you intend to keep the domain on HTTPS; browser preload requires a much longer HSTS lifetime.

## Deploying to PythonAnywhere

This project uses Django's WSGI application. PythonAnywhere runs it through the WSGI file linked from the Web tab; it does not use the project's `myportfolio/wsgi.py` as the Web tab configuration. Follow PythonAnywhere's [existing Django project guide](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) and use **Manual Configuration**.

Before choosing the free plan, review PythonAnywhere's [current free-account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/). Its published limits are **512 MiB of disk**, **one web app with one web worker**, and a **one-month web-app expiry**. Confirm the limits and expiry/renewal details shown for your own account before relying on it for an always-available site. Budget the disk for the project, virtual environment, collected static files, SQLite database, and logs; Cloudinary-backed uploads keep profile and project media off the account's local disk.

Django 6.1 requires Python 3.12 or newer. PythonAnywhere currently offers Python 3.13 on its newer `innit` system image, so choose Python 3.13 for both the virtualenv and Web app. Older `haggis` system images do not offer a compatible version; upgrade the account's system image first if needed. See [PythonAnywhere's Python version list](https://help.pythonanywhere.com/pages/PythonVersions/) and [Django's compatibility table](https://docs.djangoproject.com/en/6.1/releases/6.1/#python-compatibility).

### 1. Upload the project and install its dependencies

Upload/clone the current project into your home directory. In a PythonAnywhere Bash console, create and activate a Python 3.13 virtualenv, then install the requirements:

```bash
mkvirtualenv --python=/usr/bin/python3.13 portfolio-venv
workon portfolio-venv
cd ~/portfolio
pip install -r requirements.txt
```

Use the path where you placed the folder containing `manage.py` in place of `~/portfolio`.

### 2. Configure the Web app and WSGI file

In the Web tab, create a **Manual Configuration** app using Python 3.13. Set its virtualenv and source/working directory. Edit the WSGI file linked from that page; replace its contents with this and substitute your PythonAnywhere username and project path:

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

Create a private `.env` file in the project root using `.env.example` as a guide. The `settings.py` file also loads this file for management commands. Set `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS=PA_USERNAME.pythonanywhere.com`, `HTTPS_ONLY=True`, and `TRUST_X_FORWARDED_PROTO=False`. Add your real domain to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` if you use one. Do not upload `.env` to a public repository.

Once the site loads over HTTPS, enable **Force HTTPS** in the Web tab. PythonAnywhere provides the original HTTPS scheme through WSGI, so the app should not trust `X-Forwarded-Proto` there. The project keeps secure cookies and its conservative one-hour HSTS policy enabled when `HTTPS_ONLY=True`.

### 3. Choose a database

PythonAnywhere provides SQLite to all accounts, but its documentation does not recommend SQLite for production because of filesystem performance. MySQL is available on paid accounts and some older free accounts; this project currently supports SQLite and PostgreSQL URLs, not MySQL. PythonAnywhere-hosted PostgreSQL is a paid add-on. If you use it, create an application database/user and set `DATABASE_URL` using the hostname, port, database, username, and password from PythonAnywhere. Django 6.1 requires PostgreSQL 15 or newer and psycopg 3.1.12 or newer; the psycopg binary package is in `requirements.txt`.

With no `DATABASE_URL`, the app uses `db.sqlite3` in the project folder. If you use SQLite and want to retain the local portfolio data, transfer your existing database file securely to that path. If you switch to PostgreSQL, migrations create the schema but do not copy the SQLite profile, projects, experience, or contact messages; export/import records you want to keep. Sync uploaded files separately.

### 4. Apply migrations and collect static files

In a Bash console with the virtualenv active, run:

```bash
cd ~/portfolio
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

In the Web tab's **Static Files** section, add a mapping from URL `/static/` to the absolute path `/home/PA_USERNAME/portfolio/staticfiles`. Reload the Web app after changing the mapping. Uploaded photos, CVs, and project media use Cloudinary; do not add a PythonAnywhere `/media/` mapping for them. See PythonAnywhere's [Django static files instructions](https://help.pythonanywhere.com/pages/DjangoStaticFiles/).

Run `python manage.py sync_media_to_cloudinary` from a machine where the original files under `MEDIA_ROOT` exist. For this project, that is usually your development machine. On a free PythonAnywhere account, Cloudinary API access may depend on the outbound allowlist; free accounts are restricted to allowlisted sites, while paid accounts have unrestricted outbound internet. If admin uploads fail from PythonAnywhere, sync the files from your development machine or request that Cloudinary's API host be allowlisted.

Gmail SMTP uses outbound port 587. Free PythonAnywhere accounts restrict outbound access to HTTP/HTTPS and allowlisted destinations, so Gmail SMTP notifications will not work there; messages are still saved and the visitor still sees success. Use a paid account or an email provider with an HTTP API accessible from your plan if you need notifications. Paid accounts have unrestricted outbound internet. See [PythonAnywhere's network restrictions](https://help.pythonanywhere.com/pages/403ForbiddenError/).

With one web worker, the local-memory rate-limit cache is shared by that worker. If your account or plan runs multiple workers, configure a shared Redis service using `REDIS_URL` or the rate counter will be separate per worker.

The local media folder is ignored by Git. Do not commit uploaded CVs, profile images, API credentials, databases, virtual environments, or generated test reports.

## Tests

Install test dependencies and run Django's suite:

```powershell
python -m pip install -r requirements-dev.txt
python manage.py test
```

Run the browser tests (Node.js required):

```powershell
npm ci
npx playwright install
npm run test:e2e
```

The Django suite covers form validation, HTTPS-proxy CSRF, the contact rate limit, admin permissions, and project content. `npm run test:e2e` runs Chromium, Firefox, and WebKit checks for the theme, copy controls, contact form success/error/rate-limit feedback, static and preview assets, typography, mobile navigation, project detail content, and the responsive video player/pop-out UI. The Drive player test uses a test-only project and a mocked Drive response; it checks sizing and opening the share link, not playback of a real video.

On this Windows machine, Firefox crashes before Playwright can open a page (`browserContext.newPage: Target crashed`). The new video UI check passed locally in Chromium and WebKit. To run the remaining browser suite locally while diagnosing Firefox, use `npx playwright test --project=chromium --project=webkit`; CI installs and runs all three engines.

## GitHub projects

The project records are seeded from the relevant public repositories under [Tasneem849](https://github.com/Tasneem849). Initial gallery images reference existing public repository or README assets. Add walkthrough links in Admin when you have videos to share.
