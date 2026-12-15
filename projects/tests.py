from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, models
from django.test import TestCase
from django.urls import reverse

from .admin import ProjectAdmin
from .models import Project, ProjectImage, ProjectVideo


def create_project(title, *, featured=False, order=0, tech_stack="Django, Python, "):
    return Project.objects.create(
        title=title,
        description=f"Details for {title}.",
        summary=f"A short summary of {title}.",
        tech_stack=tech_stack,
        github_url="https://github.com/example/project",
        featured=featured,
        order=order,
    )


class ProjectModelTests(TestCase):
    def test_title_generates_a_slug_and_technology_list(self):
        project = create_project(
            "Portfolio Test Project", tech_stack="Django, Python,  PostgreSQL, "
        )

        self.assertEqual(project.slug, "portfolio-test-project")
        self.assertEqual(project.tech_stack_list, ["Django", "Python", "PostgreSQL"])

    def test_projects_with_duplicate_titles_receive_distinct_slugs(self):
        first = create_project("Duplicate Project Title")
        second = create_project("Duplicate Project Title")

        self.assertEqual(first.slug, "duplicate-project-title")
        self.assertRegex(second.slug, r"^duplicate-project-title-[0-9a-f]{12}$")
        self.assertNotEqual(first.slug, second.slug)

    def test_slug_unique_constraint_race_retries_with_a_suffix(self):
        project = Project(
            title="Concurrent Project Title",
            description="Details about a concurrently created project.",
            tech_stack="Django",
            github_url="https://github.com/example/project",
        )
        original_model_save = models.Model.save
        save_attempts = 0
        slug_checks = iter((False, True, False))

        def save_with_unique_race(instance, *args, **kwargs):
            nonlocal save_attempts
            if instance is project and save_attempts == 0:
                save_attempts += 1
                raise IntegrityError("simulated concurrent slug insert")
            return original_model_save(instance, *args, **kwargs)

        def pretend_slug_lookup(*args, **kwargs):
            return SimpleNamespace(exists=lambda: next(slug_checks))

        with patch.object(
            Project.objects, "filter", side_effect=pretend_slug_lookup
        ), patch.object(
            models.Model,
            "save",
            autospec=True,
            side_effect=save_with_unique_race,
        ):
            project.save()

        self.assertEqual(save_attempts, 1)
        self.assertRegex(project.slug, r"^concurrent-project-title-[0-9a-f]{12}$")
        self.assertTrue(Project.objects.filter(pk=project.pk).exists())

    def test_non_latin_and_symbol_titles_receive_nonempty_fallback_slugs(self):
        for title in ("排球团队管理", "🏐!!!"):
            with self.subTest(title=title):
                project = create_project(title)
                self.assertRegex(project.slug, r"^project-[0-9a-f]{12}$")

    def test_only_supported_video_hosts_are_embedded(self):
        project = create_project("Video Provider Test Project")
        project.video_url = "https://youtu.be/abc123"
        self.assertEqual(
            project.video_embed_url,
            "https://www.youtube-nocookie.com/embed/abc123",
        )
        project.video_url = "https://example.com/video/abc123"
        self.assertEqual(project.video_embed_url, "")

    def test_google_drive_share_urls_become_english_preview_embeds(self):
        project = create_project("Google Drive Video Test Project")
        share_urls = (
            "https://drive.google.com/file/d/abcDEF_123-xyz/view?usp=sharing",
            "https://drive.google.com/open?id=abcDEF_123-xyz",
            "https://drive.google.com/uc?export=download&id=abcDEF_123-xyz",
        )

        for share_url in share_urls:
            with self.subTest(share_url=share_url):
                project.video_url = share_url
                self.assertEqual(
                    project.video_embed_url,
                    "https://drive.google.com/file/d/abcDEF_123-xyz/preview?hl=en",
                )
                self.assertTrue(project.video_is_google_drive)

        project.video_url = "https://notdrive.example/file/d/abcDEF_123-xyz/view"
        self.assertEqual(project.video_embed_url, "")
        self.assertFalse(project.video_is_google_drive)

    def test_blank_gallery_rows_do_not_hide_a_valid_cover_image(self):
        project = create_project("Cover Image Test Project")
        ProjectImage.objects.create(project=project, caption="Empty admin row")
        cover = ProjectImage.objects.create(
            project=project,
            image_url="https://images.example.com/cover.png",
            caption="Cover image",
        )

        self.assertEqual(project.cover_image, cover)
        self.assertEqual(project.gallery_images, [cover])

    def test_gallery_image_url_requires_https(self):
        project = create_project("HTTPS Gallery Validation Project")
        valid_image = ProjectImage(
            project=project,
            image_url="https://images.example.com/cover.png",
        )
        insecure_image = ProjectImage(
            project=project,
            image_url="http://images.example.com/cover.png",
        )

        valid_image.full_clean()
        with self.assertRaises(ValidationError):
            insecure_image.full_clean()


class GalleryImageUrlMigrationTests(TestCase):
    def test_existing_http_gallery_urls_are_upgraded_to_https(self):
        project = create_project("Legacy Gallery URL Migration Project")
        image = ProjectImage.objects.create(
            project=project,
            image_url="http://images.example.com/gallery/photo.png?size=large",
        )
        long_http_url = "http://images.example.com/" + "a" * (
            200 - len("http://images.example.com/")
        )
        long_image = ProjectImage.objects.create(
            project=project,
            image_url=long_http_url,
        )
        migration = import_module(
            "projects.migrations.0010_upgrade_http_gallery_urls"
        )
        historical_apps = SimpleNamespace(get_model=lambda app, model: ProjectImage)
        schema_editor = SimpleNamespace(connection=connection)

        migration.upgrade_http_gallery_urls(historical_apps, schema_editor)

        image.refresh_from_db()
        self.assertEqual(
            image.image_url,
            "https://images.example.com/gallery/photo.png?size=large",
        )
        long_image.refresh_from_db()
        self.assertEqual(long_image.image_url, "https://" + long_http_url[7:])
        self.assertEqual(len(long_image.image_url), 201)


class ProjectPageTests(TestCase):
    def test_vbos_project_is_seeded_and_marked_in_development(self):
        project = Project.objects.get(
            github_url="https://github.com/Tasneem849/volleyball-team-manager"
        )

        self.assertEqual(project.title, "VBOS — Volleyball Operating System")
        self.assertEqual(project.slug, "volleyball-operating-system")
        self.assertEqual(project.status, "in_development")
        self.assertIn("WPF", project.tech_stack)

        listing = self.client.get(reverse("projects_page"))
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, "In development")
        self.assertContains(listing, project.github_url)

        detail = self.client.get(reverse("project_detail", args=[project.slug]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "The project is under active development.")
        self.assertContains(detail, "In development")

    def test_projects_page_shows_all_projects_in_configured_order(self):
        later = create_project("Later Portfolio Test Project", order=20)
        earlier = create_project("Earlier Portfolio Test Project", order=10)

        response = self.client.get(reverse("projects_page"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, earlier.title)
        self.assertContains(response, later.title)
        self.assertLess(
            response.content.index(earlier.title.encode()),
            response.content.index(later.title.encode()),
        )
        self.assertContains(response, "data-theme-toggle")

    def test_homepage_shows_featured_projects_only(self):
        featured = create_project("Featured Portfolio Test Project", featured=True)
        not_featured = create_project("Unfeatured Portfolio Test Project", featured=False)

        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, featured.title)
        self.assertNotContains(response, not_featured.title)

    def test_cards_show_only_the_summary_while_detail_keeps_the_full_description(self):
        description = "FULL_DESCRIPTION_ONLY_ON_THE_DETAIL_PAGE " + ("Long project details. " * 30)
        project = Project.objects.create(
            title="Summary Only Card Test",
            summary="A concise card summary.",
            description=description,
            tech_stack="Django, Python",
            github_url="https://github.com/example/project",
            featured=True,
        )

        for url in (reverse("index"), reverse("projects_page")):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, project.summary)
                self.assertNotContains(response, "FULL_DESCRIPTION_ONLY_ON_THE_DETAIL_PAGE")

        detail = self.client.get(reverse("project_detail", args=[project.slug]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "FULL_DESCRIPTION_ONLY_ON_THE_DETAIL_PAGE")

    def test_non_latin_featured_title_does_not_break_project_pages(self):
        featured = create_project("排球团队管理", featured=True)
        symbols = create_project("!!! @@@")

        self.assertTrue(featured.slug)
        self.assertTrue(symbols.slug)
        self.assertEqual(self.client.get(reverse("index")).status_code, 200)
        self.assertEqual(self.client.get(reverse("projects_page")).status_code, 200)

    def test_project_detail_renders_gallery_videos_and_demo_access(self):
        project = create_project("Detailed Portfolio Test Project", tech_stack="Django, Python")
        project.demo_credentials = "username: demo@example.com; password: sample-only"
        project.video_url = "https://www.youtube.com/watch?v=abc123"
        project.save()
        ProjectImage.objects.create(
            project=project,
            image_url="https://images.example.com/project-home.png",
            caption="Project home screen",
        )
        ProjectVideo.objects.create(
            project=project,
            video_url="https://vimeo.com/12345678",
            caption="Feature walkthrough",
        )
        ProjectVideo.objects.create(
            project=project,
            video_url="https://drive.google.com/file/d/driveABC_123/view?usp=sharing",
            caption="Google Drive showcase",
        )

        response = self.client.get(reverse("project_detail", args=[project.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Project description")
        self.assertContains(response, "Project home screen")
        self.assertContains(response, "https://images.example.com/project-home.png")
        self.assertContains(response, "https://www.youtube-nocookie.com/embed/abc123")
        self.assertContains(response, "https://player.vimeo.com/video/12345678")
        self.assertContains(
            response,
            "https://drive.google.com/file/d/driveABC_123/preview?hl=en",
        )
        self.assertContains(response, "Feature walkthrough")
        self.assertContains(response, "Google Drive showcase")
        self.assertContains(
            response,
            'class="video-caption-link" href="https://vimeo.com/12345678" target="_blank" rel="noopener noreferrer"',
        )
        self.assertContains(response, 'aria-label="Open video in a new tab"')
        self.assertContains(response, "project-videos-section")
        policy = response.headers.get("Content-Security-Policy", "")
        self.assertIn("frame-src", policy)
        self.assertIn("https://www.youtube-nocookie.com", policy)
        self.assertIn("https://player.vimeo.com", policy)
        self.assertIn("https://www.loom.com", policy)
        self.assertIn("https://drive.google.com", policy)
        self.assertIn("media-src 'self'", policy)
        self.assertContains(response, "username: demo@example.com")
        self.assertContains(response, 'property="og:title"')

    def test_project_detail_returns_404_for_unknown_slug(self):
        response = self.client.get(reverse("project_detail", args=["missing-project"]))

        self.assertEqual(response.status_code, 404)

    def test_project_detail_hides_empty_gallery_and_video_sections(self):
        project = create_project("Text Only Portfolio Test Project")

        response = self.client.get(reverse("project_detail", args=[project.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'aria-labelledby="project-gallery-heading"')
        self.assertNotContains(response, 'aria-labelledby="project-videos-heading"')

    def test_featured_status_is_editable_in_the_admin_project_list(self):
        project = create_project("Admin Featured Project")
        self.assertIn("featured", ProjectAdmin.list_editable)

        admin_user = get_user_model().objects.create_superuser(
            username="project-admin",
            email="project-admin@example.com",
            password="test-password-123",
        )
        self.client.force_login(admin_user)
        changelist_url = reverse("admin:projects_project_changelist")
        response = self.client.get(changelist_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="form-0-featured"')
        self.assertContains(response, 'name="form-0-status"')
        self.assertIn(Project, admin.site._registry)

        result_list = response.context["cl"].result_list
        project_index = list(result_list).index(project)
        form_data = {
            "_save": "Save",
            "form-TOTAL_FORMS": str(len(result_list)),
            "form-INITIAL_FORMS": str(len(result_list)),
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
        }
        for index, item in enumerate(result_list):
            form_data[f"form-{index}-id"] = str(item.pk)
            form_data[f"form-{index}-order"] = str(item.order)
            form_data[f"form-{index}-status"] = (
                "in_development" if index == project_index else item.status
            )
            if item.featured or index == project_index:
                form_data[f"form-{index}-featured"] = "on"

        response = self.client.post(changelist_url, form_data, follow=True)

        self.assertEqual(response.status_code, 200)
        project.refresh_from_db()
        self.assertTrue(project.featured)
        self.assertEqual(project.status, "in_development")
        homepage = self.client.get(reverse("index"))
        self.assertContains(homepage, project.title)

