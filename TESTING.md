# Testing the portfolio

The automated checks are split into Django regression tests and Playwright browser tests. Django tests use an isolated test database, a local in-memory email backend, and mocked DNS responses. Playwright starts Django with `DEBUG=False`, collects static files, and checks the public experience in Chromium, Firefox, and WebKit. The browser server uses an isolated `playwright.sqlite3` database and placeholder Cloudinary credentials, so it does not access the local portfolio database or upload media.

## Run Django tests in VS Code

In PowerShell, activate the project environment and run:

```powershell
.\venv\Scripts\Activate.ps1
$env:SECRET_KEY = "local-test-key-not-for-production"
$env:DEBUG = "True"
$env:ALLOWED_HOSTS = "127.0.0.1,localhost"
python manage.py check
python manage.py makemigrations --check --dry-run
python -Wa -m coverage run --branch --source=core,projects manage.py test
python -m coverage report -m
python -m coverage html
```

Open `htmlcov\index.html` for the coverage details. These commands do not send email or make DNS requests from the Django tests.

## Run the browser tests

Install Node.js 24, then install the locked JavaScript dependencies and browser engines once:

```powershell
npm ci
npx playwright install
```

Run all browser checks:

```powershell
npm run test:e2e
```

This command includes Chromium, Firefox, and WebKit. On the current Windows machine, Firefox crashes during startup with `browserContext.newPage: Target crashed`; run `npx playwright test --project=chromium --project=webkit` for the local engines that launch successfully. CI installs and runs all three browsers.

The Playwright config runs migrations, collects static files, and starts an isolated Django server at `http://127.0.0.1:8001` with production-style static serving. It uses a dedicated port and always starts its own server, so it does not attach to a development server you may already have running. To inspect or debug the run:

```powershell
npm run test:e2e:ui
npm run test:e2e:report
```

The browser suite verifies saved theme choice across pages, the light and dark palettes, clipboard feedback, contact form success and failed-response handling, the responsive Google Drive player sizing and pop-out link, and that WhiteNoise serves the collected CSS and theme script with `DEBUG=False`. The clipboard permission check runs in Chromium; the other browser checks run in all three engines.

## What is covered by Django tests

- Contact form email and DNS behavior, including temporary DNS failures and rejected line breaks.
- Contact persistence, `Reply-To`, send-failure logging, visitor feedback, and the honeypot.
- Profile admin add blocking and editing access without losing existing media references.
- Cloudinary media sync directory checks, upload/skip behavior, with storage mocked.
- Project ordering, project slugs and technology tags, featured homepage selection, and theme controls on both pages.

## Automated CI

`.github/workflows/tests.yml` runs Django checks, migration consistency, the regression suite with branch coverage, and the cross-browser suite on every push and pull request. Reports are retained as workflow artifacts for seven days.
