import os
import sys
from pathlib import Path
from unittest.mock import patch


BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myportfolio.settings")

import django  # noqa: E402 -- Django settings require DJANGO_SETTINGS_MODULE above.

django.setup()

from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402


def main():
    # Keep browser tests on the real Django view/database path without sending
    # test submissions to the configured SMTP server.
    settings.MAILERS["default"]["BACKEND"] = "django.core.mail.backends.locmem.EmailBackend"
    # The isolated browser-test server uses plain localhost HTTP. Settings
    # import with HTTPS_ONLY=True so production configuration validation runs;
    # disable redirects and secure cookies only in this test runner.
    settings.SECURE_SSL_REDIRECT = False
    settings.SESSION_COOKIE_SECURE = False
    settings.CSRF_COOKIE_SECURE = False
    settings.SECURE_HSTS_SECONDS = 0
    call_command("migrate", interactive=False)
    # Add a deterministic video fixture only to Playwright's isolated database.
    # The real portfolio data and public project list are not modified.
    from projects.models import Project

    Project.objects.update_or_create(
        slug="playwright-video-ui",
        defaults={
            "title": "Playwright Video UI Fixture",
            "summary": "An isolated project used to check the embedded video interface.",
            "description": "This project record exists only in the browser-test database.",
            "tech_stack": "Django, Playwright",
            "github_url": "https://github.com/",
            "video_url": "https://drive.google.com/file/d/playwright-drive-video-123/view?usp=sharing",
            "featured": False,
        },
    )
    call_command("collectstatic", interactive=False)
    # DNS behavior is covered by Django unit tests. Keep browser submissions
    # deterministic and fast without replacing the Django HTTP responses.
    with patch("core.forms.dns.resolver.resolve", return_value=[object()]):
        call_command("runserver", "127.0.0.1:8001", use_reloader=False)


if __name__ == "__main__":
    main()
