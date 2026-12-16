# Operations and configuration

This guide covers the portfolio's email, uploaded media, proxy, rate-limit, and security settings. Environment variables are documented in [`.env.example`](../.env.example). Keep `.env`, uploaded files, database files, and credentials private.

## Contact form and email

The contact form accepts messages up to 5,000 characters. Valid submissions are limited to five per client IP per hour by default; invalid submissions do not consume the allowance. Set `CONTACT_FORM_RATE_LIMIT` to another Django rate such as `3/h` or `10/m` to change it. Counters use Django's configured cache.

The app sends contact notifications over Gmail SMTP by default. Configure `EMAIL_HOST_USER` with the Gmail address and `EMAIL_HOST_PASSWORD` with a Google App Password (not the account password); Google requires 2-Step Verification to create one. See [Google's App Password help](https://support.google.com/accounts/answer/185833). If credentials are missing, rejected, or SMTP is unavailable, the message remains saved and the visitor still sees a success confirmation; the delivery error is logged for the site owner.

PythonAnywhere's free-account documentation lists Gmail SMTP as an exception to its general outbound restrictions. Use `smtp.gmail.com` on port `587` with STARTTLS, as configured by default. Gmail delivery can still be interrupted when Google changes server IPs and PythonAnywhere needs to update firewall rules; see this [PythonAnywhere staff discussion of a 2026 outage](https://www.pythonanywhere.com/forums/topic/36713/). Test from the deployed account and inspect its web app error log if sending fails. Other SMTP providers generally require a paid PythonAnywhere account; an HTTP email API may work on a free account if its endpoint is allowlisted.

To send a one-time test email from the configured account, run this from the project root in the active virtual environment. It sends a real email to `EMAIL_HOST_USER`:

```bash
python manage.py shell -c "from django.conf import settings; from django.core.mail import send_mail; send_mail('Portfolio SMTP test', 'Test message from the deployed portfolio.', settings.DEFAULT_FROM_EMAIL, [settings.EMAIL_HOST_USER], fail_silently=False)"
```

A successful send returns `1`; a network or authentication exception means SMTP is not working from that environment yet. Then submit the contact form once to verify the website flow.

## Client IP and rate limits behind a proxy

Behind a reverse proxy, the contact limiter reads the visitor address from `X-Forwarded-For`. In production, `RATELIMIT_TRUSTED_PROXY_COUNT` is required and must equal the number of trusted proxies that append their connecting peer's address to that header. PythonAnywhere normally uses `1`, after verifying the forwarded-address chain. Set it to `0` when the app is directly reachable to ignore `X-Forwarded-For` and use `REMOTE_ADDR` for both contact-form limits and Django Admin lockouts. In development only, the code default is `1` if the variable is omitted; `.env.example` explicitly uses `0`. The proxy must remove or safely append to incoming `X-Forwarded-For` values, and the app should only receive forwarded headers from those trusted proxies. If the header is missing, too short for the configured hop count, or contains an invalid selected address, the app falls back to `REMOTE_ADDR`.

When `DEBUG=True`, contact notifications use Django's console email backend and are printed in the development terminal instead of attempting SMTP. Production (`DEBUG=False`) uses the configured SMTP backend.

PythonAnywhere supplies the client address in this header; verify the request metadata and set the count to the number of trusted hops (usually `1`). For one-process local development, the app uses local-memory cache. With multiple workers or instances, configure a shared Redis service through `REDIS_URL`; local-memory counters are separate per worker. The Redis client is included in `requirements.txt`.

Django Admin login attempts are limited to five failures per client IP in a 30-minute window by django-axes. The lockout applies to `/admin/`, successful authentication resets the failure count, and the same trusted proxy IP handling is used for this protection.

## Profile image, CVs, and Cloudinary

The public homepage uses the Profile's **General CV (public)** field; keep the full-stack CV there. The optional **QA CV (admin only)** field is retained for tailored applications and is not linked publicly. Both CV fields accept PDF files only and validate the file extension and PDF header. The QA CV upload is stored under a random object name, but Cloudinary delivery URLs are still public to anyone who knows them; do not treat the random name as access control. The previously predictable QA CV object was deleted, and its database reference is cleared by migration `core.0011`; upload the QA CV again in Admin if you want to retain it.

The profile photo, CVs, and project uploads use Cloudinary in production. Set `CLOUDINARY_URL`, or configure `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`, before uploading. If the original files already exist under local `media/`, run this command from the project root on a machine that can access those files:

```bash
python manage.py sync_media_to_cloudinary
```

The command uploads files while preserving their names, so existing Profile file fields continue to resolve. For new files after deployment, upload them through Admin when the deployed app has Cloudinary configured, or run the sync command from an environment that has both the source files and Cloudinary credentials.

Existing gallery URLs that use `http://` are upgraded to `https://` by a database migration. Confirm the image host serves the same path over HTTPS after deployment.

On Cloudinary Free, public PDF delivery is blocked by default. In the Cloudinary Console, open the correct product environment's **Security** settings and enable **Allow delivery of PDF and ZIP files** before expecting CV links to work. If a PDF URL was requested before enabling delivery, the blocked response may be cached; wait for expiry or invalidate the cached asset. See [Cloudinary's PDF delivery settings](https://cloudinary.com/documentation/image_delivery_options#pdf_delivery).

On a free PythonAnywhere account, outbound Cloudinary API access may depend on its allowlist. If admin uploads fail there, sync files from your development machine or ask PythonAnywhere to allowlist Cloudinary's API host. PythonAnywhere paid accounts have unrestricted outbound internet. The `CLOUDINARY_URL` value is a credential; do not commit it.

## HTTPS, proxy headers, and security headers

The app ignores `X-Forwarded-Proto` by default. Set `TRUST_X_FORWARDED_PROTO=True` only when the hosting proxy reliably overwrites that header with the original request scheme. PythonAnywhere provides HTTPS through WSGI; leave this setting `False` there and enable **Force HTTPS** in the Web tab. Set `ALLOWED_HOSTS` and, when needed, `CSRF_TRUSTED_ORIGINS` as comma-separated host names and full origins.

HTTPS protections default to the inverse of `DEBUG`: they are off for local `DEBUG=True` development and on for `DEBUG=False`, including HTTPS redirects, secure session and CSRF cookies, and one hour of HSTS. Production startup rejects `HTTPS_ONLY=False`, so copying `.env.example` and changing only `DEBUG=False` cannot silently leave these protections disabled. Leave `HTTPS_ONLY` blank locally or set it to `True` when testing local HTTPS.

The site sends a Content Security Policy. Public pages allow scripts from same-origin files; the policy also permits inline scripts only when they carry the response nonce. Styles and fonts allow Google Fonts, gallery images require HTTPS, and embedded video iframes are limited to YouTube, Vimeo, Loom, and Google Drive. Current templates do not use `<video>` or `<audio>` elements, so `media-src` is restricted to same-origin. Django Admin receives a separate policy because its built-in pages use inline scripts and styles. If you add another embedded-video provider, add its origin to `frame-src` in `myportfolio/settings.py`.

The one-hour HSTS policy is intentionally conservative, so `python manage.py check --deploy` can still report `security.W005` and `security.W021`, which ask to extend HSTS to subdomains and opt into browser preload. Revisit the policy once every subdomain is HTTPS-only. Increase the HSTS lifetime, include subdomains, or request preload only if the domain and all subdomains can remain HTTPS-only; browser preload requires a much longer HSTS lifetime.
