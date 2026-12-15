import smtplib
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import dns.exception
import dns.resolver
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command, CommandError
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import path, reverse
from urllib.error import HTTPError

from myportfolio.settings import (
    _get_bool_env,
    _get_csv_env,
    _get_email_backend,
    _get_secure_proxy_ssl_header,
    _get_trusted_proxy_count,
    _validate_production_security,
)
from .forms import ContactForm
from .models import ContactMessage, Profile
from .ratelimit import client_ip
from myportfolio.storage import PortfolioMediaStorage


LOC_MEM_MAILER = {
    "default": {
        "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
        "OPTIONS": {},
    }
}

LOC_MEM_CACHE = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "portfolio-contact-tests",
    }
}


def _raise_test_server_error(request):
    raise RuntimeError("Intentional test server error.")


# Used only while ProductionLoggingTests overrides ROOT_URLCONF.
urlpatterns = [path("_test-server-error/", _raise_test_server_error)]


def contact_data(**overrides):
    data = {
        "name": "Tasneem Mohamed",
        "email": "visitor@example.com",
        "message": "I would like to discuss a project.",
    }
    data.update(overrides)
    return data


class ClientIpTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @override_settings(RATELIMIT_TRUSTED_PROXY_COUNT=1)
    def test_uses_client_address_before_one_proxy_and_ignores_spoofed_prefix(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.2",
            HTTP_X_FORWARDED_FOR="198.51.100.99, 203.0.113.24",
        )

        self.assertEqual(client_ip(request), "203.0.113.24")

    @override_settings(RATELIMIT_TRUSTED_PROXY_COUNT=2)
    def test_selects_client_before_two_proxy_hops(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.3",
            HTTP_X_FORWARDED_FOR="198.51.100.99, 203.0.113.24, 10.0.0.2",
        )

        self.assertEqual(client_ip(request), "203.0.113.24")

    @override_settings(RATELIMIT_TRUSTED_PROXY_COUNT=2)
    def test_falls_back_to_remote_address_for_missing_or_invalid_chain(self):
        request_without_header = self.factory.get("/", REMOTE_ADDR="10.0.0.3")
        request_with_short_chain = self.factory.get(
            "/", REMOTE_ADDR="10.0.0.3", HTTP_X_FORWARDED_FOR="203.0.113.24"
        )
        request_with_invalid_candidate = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.3",
            HTTP_X_FORWARDED_FOR="not-an-ip, 203.0.113.24",
        )

        self.assertEqual(client_ip(request_without_header), "10.0.0.3")
        self.assertEqual(client_ip(request_with_short_chain), "10.0.0.3")
        self.assertEqual(client_ip(request_with_invalid_candidate), "10.0.0.3")


class ProductionLoggingTests(TestCase):
    @override_settings(DEBUG=False, ROOT_URLCONF="core.tests")
    def test_unhandled_server_error_is_logged_by_django_request(self):
        client = Client(raise_request_exception=False)

        with self.assertLogs("django.request", level="ERROR") as captured:
            response = client.get("/_test-server-error/")

        self.assertEqual(response.status_code, 500)
        self.assertTrue(
            any("Internal Server Error: /_test-server-error/" in line for line in captured.output)
        )


class SecurityHeaderTests(TestCase):
    def test_public_page_receives_the_configured_content_security_policy(self):
        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        policy = response.headers.get("Content-Security-Policy", "")
        self.assertIn("default-src 'self'", policy)
        self.assertIn("script-src 'self' 'nonce-", policy)
        self.assertIn("https://drive.google.com", policy)
        self.assertIn("media-src 'self'", policy)
        for frame_origin in (
            "https://www.youtube-nocookie.com",
            "https://player.vimeo.com",
            "https://www.loom.com",
            "https://drive.google.com",
        ):
            self.assertIn(frame_origin, policy)
        self.assertNotIn("unsafe-inline", policy)

    def test_admin_receives_its_content_security_policy(self):
        response = self.client.get(reverse("admin:login"))

        self.assertEqual(response.status_code, 200)
        policy = response.headers.get("Content-Security-Policy", "")
        self.assertIn("default-src 'self'", policy)
        self.assertIn("script-src 'self' 'unsafe-inline'", policy)
        self.assertIn("frame-src 'none'", policy)
        self.assertIn("media-src 'self'", policy)
        self.assertNotIn("youtube-nocookie.com", policy)

    def test_authenticated_admin_dashboard_keeps_admin_inline_assets_usable(self):
        user = get_user_model().objects.create_superuser(
            username="csp-admin",
            email="csp-admin@example.com",
            password="test-admin-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Site administration")
        self.assertContains(response, "nav_sidebar.js")
        policy = response.headers.get("Content-Security-Policy", "")
        self.assertIn("script-src 'self' 'unsafe-inline'", policy)
        self.assertIn("style-src 'self' 'unsafe-inline'", policy)
        self.assertIn("frame-src 'none'", policy)

    def test_admin_policy_wraps_the_public_csp_middleware(self):
        admin_policy_index = settings.MIDDLEWARE.index(
            "core.middleware.AdminContentSecurityPolicyMiddleware"
        )
        public_policy_index = settings.MIDDLEWARE.index(
            "django.middleware.csp.ContentSecurityPolicyMiddleware"
        )

        self.assertLess(admin_policy_index, public_policy_index)


class EnvironmentSettingsTests(SimpleTestCase):
    def test_boolean_parser_accepts_common_true_and_false_values(self):
        for value in ("true", "  TRUE ", "1", "yes", "on"):
            with self.subTest(value=value):
                self.assertTrue(_get_bool_env("FLAG", environ={"FLAG": value}))

        for value in ("false", " FALSE ", "0", "no", "off"):
            with self.subTest(value=value):
                self.assertFalse(_get_bool_env("FLAG", environ={"FLAG": value}))

    def test_boolean_parser_uses_default_for_missing_or_blank_values(self):
        self.assertTrue(_get_bool_env("FLAG", default=True, environ={}))
        self.assertFalse(_get_bool_env("FLAG", default=False, environ={"FLAG": " "}))

    def test_blank_https_only_setting_follows_debug_mode(self):
        for debug, expected in ((True, False), (False, True)):
            with self.subTest(debug=debug):
                self.assertEqual(
                    _get_bool_env(
                        "HTTPS_ONLY",
                        default=not debug,
                        environ={"HTTPS_ONLY": ""},
                    ),
                    expected,
                )

    def test_boolean_parser_rejects_ambiguous_values(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "FLAG must be one of"):
            _get_bool_env("FLAG", environ={"FLAG": "sometimes"})

    def test_csv_parser_trims_values_and_ignores_empty_items(self):
        self.assertEqual(
            _get_csv_env(
                "ALLOWED_HOSTS",
                environ={"ALLOWED_HOSTS": " example.com, , localhost ,"},
            ),
            ["example.com", "localhost"],
        )

    def test_trusted_proxy_count_accepts_zero_and_rejects_negative_values(self):
        self.assertEqual(_get_trusted_proxy_count({}), 1)
        self.assertEqual(
            _get_trusted_proxy_count({"RATELIMIT_TRUSTED_PROXY_COUNT": "0"}), 0
        )
        with self.assertRaisesMessage(
            ImproperlyConfigured,
            "RATELIMIT_TRUSTED_PROXY_COUNT must be a non-negative integer",
        ):
            _get_trusted_proxy_count({"RATELIMIT_TRUSTED_PROXY_COUNT": "-1"})

    def test_email_backend_uses_console_for_debug_and_smtp_for_production(self):
        self.assertEqual(
            _get_email_backend(True),
            "django.core.mail.backends.console.EmailBackend",
        )
        self.assertEqual(
            _get_email_backend(False),
            "django.core.mail.backends.smtp.EmailBackend",
        )

    def test_production_rejects_missing_or_development_secret_keys(self):
        for secret_key in (None, "", "django-insecure-development-key", "replace-with-key"):
            with self.subTest(secret_key=secret_key):
                with self.assertRaisesMessage(ImproperlyConfigured, "Production requires"):
                    _validate_production_security(secret_key, False, True)

    def test_production_requires_https_hardening(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "HTTPS_ONLY must be enabled"):
            _validate_production_security("private-production-secret", False, False)

    def test_valid_production_security_settings_are_accepted(self):
        _validate_production_security("private-production-secret", False, True)

    def test_development_can_use_the_example_secret_and_http(self):
        _validate_production_security("django-insecure-example", True, False)


class ForwardedProtoSettingsTests(SimpleTestCase):
    def test_forwarded_proto_is_not_trusted_when_environment_variable_is_absent(self):
        self.assertIsNone(_get_secure_proxy_ssl_header({}))

    def test_forwarded_proto_can_be_enabled_explicitly(self):
        self.assertEqual(
            _get_secure_proxy_ssl_header({"TRUST_X_FORWARDED_PROTO": "True"}),
            ("HTTP_X_FORWARDED_PROTO", "https"),
        )

    def test_explicit_false_keeps_forwarded_proto_untrusted(self):
        self.assertIsNone(
            _get_secure_proxy_ssl_header({"TRUST_X_FORWARDED_PROTO": "False"})
        )

    def test_loaded_django_setting_uses_the_environment_configuration(self):
        self.assertEqual(
            settings.SECURE_PROXY_SSL_HEADER,
            _get_secure_proxy_ssl_header(),
        )


class AdminLoginProtectionTests(TestCase):
    def test_repeated_failed_admin_logins_are_locked_out(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username="axes-test-user",
            password="correct-test-password",
        )
        login_url = reverse("admin:login")
        remote_addr = "198.51.100.207"

        for attempt in range(settings.AXES_FAILURE_LIMIT):
            response = self.client.post(
                login_url,
                {"username": "axes-test-user", "password": "incorrect-password"},
                REMOTE_ADDR=remote_addr,
            )
            if attempt < settings.AXES_FAILURE_LIMIT - 1:
                self.assertEqual(response.status_code, 200)

        self.assertEqual(response.status_code, settings.AXES_HTTP_RESPONSE_CODE)
        self.assertContains(response, "too many login attempts", status_code=429)


class ContactFormTests(TestCase):
    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    def test_accepts_a_valid_email_and_normalizes_case(self, resolve):
        form = ContactForm(contact_data(email="Visitor@Example.com"))

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["email"], "visitor@example.com")
        resolve.assert_called_once_with("example.com", "MX")

    @patch("core.forms.dns.resolver.resolve")
    def test_rejects_a_disposable_email_without_a_dns_lookup(self, resolve):
        form = ContactForm(contact_data(email="visitor@mailinator.com"))

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
        resolve.assert_not_called()

    def test_dns_infrastructure_failures_do_not_reject_a_real_visitor(self):
        transient_errors = (
            dns.exception.Timeout,
            dns.resolver.NoNameservers,
            dns.resolver.NoResolverConfiguration,
        )
        for error_type in transient_errors:
            with self.subTest(error=error_type.__name__):
                with patch("core.forms.dns.resolver.resolve", side_effect=error_type()):
                    form = ContactForm(contact_data())
                    self.assertTrue(form.is_valid(), form.errors)

    def test_missing_or_nonexistent_mx_records_reject_the_email(self):
        permanent_errors = (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN)
        for error_type in permanent_errors:
            with self.subTest(error=error_type.__name__):
                with patch("core.forms.dns.resolver.resolve", side_effect=error_type()):
                    form = ContactForm(contact_data())
                    self.assertFalse(form.is_valid())
                    self.assertIn("email", form.errors)

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    def test_rejects_line_breaks_in_the_raw_name_value(self, resolve):
        for name in ("Tasneem\nKam al", "\r\nInjected: header"):
            with self.subTest(name=repr(name)):
                form = ContactForm(contact_data(name=name))
                self.assertFalse(form.is_valid())
                self.assertIn("name", form.errors)
        self.assertEqual(resolve.call_count, 2)

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    def test_rejects_messages_over_the_maximum_length(self, resolve):
        form = ContactForm(contact_data(message="x" * 5001))

        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)
        self.assertEqual(form.fields["message"].max_length, 5000)
        resolve.assert_called_once()


@override_settings(MAILERS=LOC_MEM_MAILER, CACHES=LOC_MEM_CACHE)
class ContactViewTests(TestCase):
    def setUp(self):
        cache.clear()

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    def test_contact_submission_is_saved_and_notification_has_reply_to(self, resolve):
        response = self.client.post(reverse("index"), contact_data(), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(response, "Thank you! Your message has been received.")
        self.assertEqual(len(mail.outbox), 1)
        profile = Profile.objects.first()
        expected_recipient = (
            profile.public_email if profile else settings.DEFAULT_FROM_EMAIL
        )
        self.assertEqual(mail.outbox[0].to, [expected_recipient])
        self.assertEqual(mail.outbox[0].from_email, settings.DEFAULT_FROM_EMAIL)
        self.assertEqual(mail.outbox[0].reply_to, ["visitor@example.com"])
        resolve.assert_called_once()

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    @patch("core.views.EmailMessage.send", side_effect=smtplib.SMTPAuthenticationError(535, b"Authentication failed"))
    def test_email_failure_is_logged_but_the_visitor_still_gets_success(self, send, resolve):
        with self.assertLogs("core.views", level="ERROR") as captured:
            response = self.client.post(reverse("index"), contact_data(), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(response, "Thank you! Your message has been received.")
        self.assertNotContains(response, "email notification failed")
        self.assertIn("Could not send email notification for contact message id=", captured.output[0])
        send.assert_called_once_with(using="default")
        resolve.assert_called_once()

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    def test_line_break_name_is_rejected_before_a_message_is_saved(self, resolve):
        response = self.client.post(
            reverse("index"), contact_data(name="Tasneem\r\nBcc: attacker@example.com")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertContains(response, "Please enter your name on one line.")
        resolve.assert_called_once()

    def test_honeypot_submission_is_dropped(self):
        response = self.client.post(
            reverse("index"), contact_data(website="bot-filled-this")
        )

        self.assertRedirects(response, reverse("index"))
        self.assertEqual(ContactMessage.objects.count(), 0)

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    def test_contact_form_rate_limit_returns_429_after_five_messages(self, resolve):
        cache.clear()
        first_visitor = {"HTTP_X_FORWARDED_FOR": "203.0.113.24"}

        for attempt in range(5):
            with self.subTest(attempt=attempt + 1):
                response = self.client.post(
                    reverse("index"), contact_data(), **first_visitor
                )
                self.assertEqual(response.status_code, 302)

        limited_response = self.client.post(
            reverse("index"), contact_data(), **first_visitor
        )

        self.assertEqual(limited_response.status_code, 429)
        self.assertContains(
            limited_response,
            "You have sent several messages recently. Please try again later.",
            status_code=429,
        )

        # A separate visitor behind the same proxy has an independent quota.
        second_visitor_response = self.client.post(
            reverse("index"),
            contact_data(email="another@example.com"),
            HTTP_X_FORWARDED_FOR="198.51.100.42",
        )

        self.assertEqual(second_visitor_response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 6)
        # Five accepted messages, the valid attempt rejected by the limiter,
        # and the separate visitor each validate the email before rate checks.
        self.assertEqual(resolve.call_count, 7)

    @patch("core.forms.dns.resolver.resolve", return_value=[object()])
    @override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_contact_submission_passes_csrf_check_behind_https_proxy(self, resolve):
        cache.clear()
        client = Client(enforce_csrf_checks=True)
        page = client.get(
            reverse("index"),
            HTTP_X_FORWARDED_PROTO="https",
            HTTP_HOST="localhost",
        )
        csrf_token = page.cookies[settings.CSRF_COOKIE_NAME].value

        response = client.post(
            reverse("index"),
            contact_data(),
            HTTP_X_FORWARDED_PROTO="https",
            HTTP_HOST="localhost",
            HTTP_ORIGIN="https://localhost",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(settings.SECURE_PROXY_SSL_HEADER, ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)
        resolve.assert_called_once()

    def test_homepage_exposes_the_theme_control(self):
        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "data-theme-toggle")
        self.assertContains(response, "js/theme.js")
        self.assertContains(response, 'maxlength="5000"')

    @override_settings(DEBUG=False)
    def test_unknown_path_uses_the_branded_not_found_page(self):
        response = self.client.get("/this-page-does-not-exist/")

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(
            response,
            "Oops! We can't find the page you were looking for.",
            status_code=404,
        )
        self.assertContains(response, 'href="/#contact"', status_code=404)


class ProfileCvValidationTests(SimpleTestCase):
    def test_both_cv_fields_accept_only_pdf_uploads(self):
        for field_name in ("cv", "qa_cv"):
            field = Profile._meta.get_field(field_name)
            with self.subTest(field=field_name):
                valid_pdf = SimpleUploadedFile(
                    "resume.pdf", b"%PDF-1.7\nvalid test content", content_type="application/pdf"
                )
                self.assertIs(field.clean(valid_pdf, None), valid_pdf)

                wrong_extension = SimpleUploadedFile("resume.txt", b"%PDF-1.7\n")
                with self.assertRaises(ValidationError):
                    field.clean(wrong_extension, None)

                fake_pdf = SimpleUploadedFile("resume.pdf", b"plain text, not a PDF")
                with self.assertRaises(ValidationError):
                    field.clean(fake_pdf, None)


class ProfileAdminTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin_user = user_model.objects.create_superuser(
            username="portfolio-admin",
            email="admin@example.com",
            password="test-password-123",
        )
        self.client.force_login(self.admin_user)
        # Migration 0003 seeds a default profile; remove it so each admin
        # permission test controls whether a profile already exists.
        Profile.objects.all().delete()

    def test_profile_can_be_added_when_none_exists(self):
        response = self.client.get(reverse("admin:core_profile_add"))

        self.assertEqual(response.status_code, 200)


    def test_existing_profile_cannot_be_added_over_or_emptied(self):
        profile = Profile.objects.create(
            title="Full-Stack Software Engineer",
            cv="cv/full-stack.pdf",
            qa_cv="cv/qa.pdf",
            photo="profile/photo.jpg",
        )

        changelist = self.client.get(reverse("admin:core_profile_changelist"))
        add_response = self.client.get(reverse("admin:core_profile_add"))
        profile.refresh_from_db()

        self.assertNotContains(changelist, "Add profile")
        self.assertEqual(add_response.status_code, 403)
        self.assertEqual(profile.cv.name, "cv/full-stack.pdf")
        self.assertEqual(profile.qa_cv.name, "cv/qa.pdf")
        self.assertEqual(profile.photo.name, "profile/photo.jpg")

    def test_profile_edit_page_remains_available(self):
        profile = Profile.objects.create(title="Full-Stack Software Engineer")

        response = self.client.get(reverse("admin:core_profile_change", args=[profile.pk]))

        self.assertEqual(response.status_code, 200)

    def test_existing_profile_cannot_be_deleted_from_admin(self):
        profile = Profile.objects.create(title="Full-Stack Software Engineer")

        response = self.client.get(reverse("admin:core_profile_delete", args=[profile.pk]))

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Profile.objects.filter(pk=profile.pk).exists())


class MediaSyncCommandTests(SimpleTestCase):
    def test_missing_media_directory_fails_with_a_command_error(self):
        with TemporaryDirectory() as temp_dir:
            media_root = Path(temp_dir) / "missing-media"
            with override_settings(MEDIA_ROOT=media_root):
                with self.assertRaisesMessage(CommandError, "Media directory does not exist"):
                    call_command("sync_media_to_cloudinary")

    def test_empty_media_directory_is_reported_without_cloudinary_calls(self):
        with TemporaryDirectory() as media_root:
            output = StringIO()
            with override_settings(MEDIA_ROOT=media_root):
                with patch(
                    "core.management.commands.sync_media_to_cloudinary.PortfolioMediaStorage"
                ) as storage_class:
                    call_command("sync_media_to_cloudinary", stdout=output)

        self.assertIn("No local media files found.", output.getvalue())
        storage_class.assert_called_once_with(remote_only=True)
        storage_class.return_value.exists.assert_not_called()
        storage_class.return_value.save.assert_not_called()

    def test_existing_remote_files_are_skipped_and_local_files_are_uploaded(self):
        with TemporaryDirectory() as media_root:
            media_path = Path(media_root)
            files = {
                "cv/already-uploaded.pdf": b"already remote",
                "cv/new-resume.pdf": b"new resume",
                "profile/photo.jpg": b"new photo",
            }
            for relative_path, content in files.items():
                local_path = media_path / relative_path
                local_path.parent.mkdir(parents=True, exist_ok=True)
                local_path.write_bytes(content)

            saved_files = []
            output = StringIO()
            with override_settings(MEDIA_ROOT=media_root):
                with patch(
                    "core.management.commands.sync_media_to_cloudinary.PortfolioMediaStorage"
                ) as storage_class:
                    storage = storage_class.return_value
                    storage.exists.side_effect = lambda name: name == "cv/already-uploaded.pdf"
                    storage.save.side_effect = lambda name, source: saved_files.append(
                        (name, source.read())
                    )
                    call_command("sync_media_to_cloudinary", stdout=output)

        self.assertEqual(
            saved_files,
            [
                ("cv/new-resume.pdf", b"new resume"),
                ("profile/photo.jpg", b"new photo"),
            ],
        )
        self.assertIn("Already in Cloudinary: cv/already-uploaded.pdf", output.getvalue())
        self.assertIn("Media sync complete. Uploaded 2; skipped 1.", output.getvalue())


class PortfolioMediaStorageTests(SimpleTestCase):
    @override_settings(DEBUG=False)
    def test_blocked_pdf_head_does_not_prevent_cv_upload(self):
        storage = PortfolioMediaStorage()
        blocked_responses = [
            HTTPError(
                "https://res.cloudinary.com/example/raw/upload/cv/test.pdf",
                status,
                "PDF delivery is disabled",
                {},
                None,
            )
            for status in (401, 403)
        ]

        with patch(
            "myportfolio.storage.cloudinary.utils.cloudinary_url",
            return_value=("https://res.cloudinary.com/example/raw/upload/cv/test.pdf", {}),
        ), patch("myportfolio.storage.urlopen", side_effect=blocked_responses), patch(
            "myportfolio.storage.cloudinary.uploader.upload"
        ) as upload:
            saved_names = [
                storage.save(f"cv/test-{status}.pdf", ContentFile(b"%PDF-test"))
                for status in (401, 403)
            ]

        self.assertEqual(saved_names, ["cv/test-401.pdf", "cv/test-403.pdf"])
        self.assertEqual(upload.call_count, 2)
        self.assertEqual(upload.call_args.kwargs["resource_type"], "raw")
        self.assertTrue(upload.call_args.kwargs["overwrite"])

    @override_settings(DEBUG=False)
    def test_blocked_non_pdf_head_still_raises(self):
        storage = PortfolioMediaStorage()
        blocked_response = HTTPError("https://example.test/image.jpg", 403, "Forbidden", {}, None)

        with patch("myportfolio.storage.cloudinary.utils.cloudinary_url", return_value=("https://example.test/image.jpg", {})), patch(
            "myportfolio.storage.urlopen", side_effect=blocked_response
        ):
            with self.assertRaises(HTTPError):
                storage.exists("projects/image.jpg")
