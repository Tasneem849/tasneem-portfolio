# Tasneem Mohamed Kamal — Portfolio

A Django portfolio for full-stack development and software quality work. Django Admin controls the profile, homepage content, projects, featured status, galleries, video links, and demo details.

## Run locally

1. Create and activate a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Install dependencies and create a local `.env` file from `.env.example`:

   ```powershell
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   Set a development `SECRET_KEY`, `DEBUG=True`, and `ALLOWED_HOSTS=127.0.0.1,localhost`. Add email and Cloudinary credentials only if you want to test those integrations locally; otherwise leave those values blank. Keep `.env` private.

3. Initialize the database and admin account, then start Django:

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

   - Portfolio: http://127.0.0.1:8000/
   - Projects: http://127.0.0.1:8000/projects/
   - Admin: http://127.0.0.1:8000/admin/

See [Operations](docs/operations.md) for email, proxy, security, and media configuration, and [PythonAnywhere deployment](docs/deployment-pythonanywhere.md) for production setup.

## Manage the portfolio

- **Profile and homepage:** In Admin, edit the existing singleton under **Profiles** to change the professional title, introduction, greeting, and section headings. Use **About highlights**, **Skill groups**, **Experiences**, and **Education** to manage homepage entries and their display order.
- **Projects:** Add and edit projects under **Projects**. Their featured flag and display order control the homepage; all projects appear on the projects page. Smaller order numbers appear first. A project supports a description, technology stack, repository/demo links, public demo credentials, cover image, gallery, and video links. Keep demo credentials limited to accounts intentionally created for public use.
- **Video and gallery:** YouTube, Vimeo, Loom, and Google Drive videos are embedded on project detail pages; other video URLs appear as safe links. For a Drive video, grant **Anyone with the link — Viewer** access. Gallery URL entries should be stable, public HTTPS image links. File uploads use configured media storage.
- **CV and profile image:** The public homepage displays the single **General CV (public)** field; keep the full-stack CV there. **QA CV (admin only)** is retained for tailored applications and is not linked publicly. Uploaded files use Cloudinary in production; setup and syncing instructions are in [Operations](docs/operations.md).

Homepage content is initially supplied by migrations. Smaller `Order` values appear first. After migration, use Admin to customize it; edit the existing Profile record rather than adding another.

## Checks

Install development dependencies and run the Django, lint, and browser suites:

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python manage.py test
npm ci
npx playwright install
npm run test:e2e
```

The browser suite covers Chromium, Firefox, and WebKit, including theme and mobile navigation behavior, contact form responses, project details, and video player sizing/pop-out interaction. The Google Drive UI test uses a test project and mocked response; it does not verify playback of a real video. On this Windows machine Firefox has crashed before opening a page; while diagnosing it, run `npx playwright test --project=chromium --project=webkit`.

## GitHub projects

Project records are seeded from relevant public repositories under [Tasneem849](https://github.com/Tasneem849). Initial gallery images reference public repository or README assets. Add walkthrough links in Admin when videos are available.
