import re
from uuid import uuid4

from django.core.validators import URLValidator
from django.db import IntegrityError, models, transaction
from django.utils.text import slugify


class Project(models.Model):
    STATUS_CHOICES = [
        ("", "Not specified"),
        ("in_development", "In development"),
        ("completed", "Completed"),
    ]

    title = models.CharField(max_length=100)
    slug = models.SlugField(
        unique=True,
        blank=True,
    )
    summary = models.CharField(
        max_length=250,
        blank=True,
        help_text="A one-sentence pitch shown on the project card (optional).",
    )
    description = models.TextField(
        help_text=(
            "A detailed description of the project, including its purpose, "
            "features, and any other relevant information."
        ),
    )
    tech_stack = models.CharField(
        max_length=250,
        help_text=(
            "A comma-separated list of technologies used in the project "
            "(e.g., Python, Django, React, Docker)."
        ),
    )
    thumbnail = models.ImageField(
        upload_to='projects/',
        blank=True,
        null=True,
    )

    live_url = models.URLField(blank=True)
    live_link_label = models.CharField(
        max_length=40,
        blank=True,
        default="",
        help_text="Optional custom label for the live project link. Leave blank to show ‘Live demo’.",
    )
    video_url = models.URLField(
        blank=True,
        help_text=(
            "Optional featured YouTube, Vimeo, Loom, or Google Drive video link. "
            "Drive files must allow anyone with the link to view."
        ),
    )
    github_url = models.URLField()
    demo_credentials = models.CharField(
        max_length=150,
        blank=True,
        help_text=(
            "Optional guest login (e.g., username: demo@example.com, "
            "password: demo123)."
        ),
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        blank=True,
        default="",
        help_text="Optional project status shown on project cards and detail pages.",
    )
    featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            needs_fallback = not base_slug
            max_length = self._meta.get_field("slug").max_length
            base_slug = (base_slug or "project")[:max_length]

            def slug_is_taken(candidate):
                projects = type(self).objects.filter(slug=candidate)
                if self.pk is not None:
                    projects = projects.exclude(pk=self.pk)
                return projects.exists()

            # Keep the existing fallback shape for titles that cannot be
            # transliterated, and add a random suffix when a title slug is
            # already in use. Truncating the base keeps the result within the
            # SlugField limit even when the project title is long.
            needs_suffix = needs_fallback or slug_is_taken(base_slug)
            while True:
                if needs_suffix:
                    while True:
                        suffix = uuid4().hex[:12]
                        slug_stem = base_slug[: max_length - len(suffix) - 1]
                        candidate = f"{slug_stem}-{suffix}"
                        if not slug_is_taken(candidate):
                            break
                else:
                    candidate = base_slug

                self.slug = candidate
                try:
                    # The savepoint lets us recover from a concurrent unique
                    # slug insert without leaving an enclosing transaction
                    # (including Django TestCase) marked as broken.
                    with transaction.atomic():
                        return super().save(*args, **kwargs)
                except IntegrityError:
                    # Only retry when another row now owns this candidate.
                    # Re-raise unrelated integrity failures unchanged.
                    if not slug_is_taken(candidate):
                        raise
                    needs_suffix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def tech_stack_list(self):
        return [tech.strip() for tech in self.tech_stack.split(',') if tech.strip()]

    @property
    def gallery_images(self):
        return [
            image
            for image in self.images.all()
            if image.image or image.image_url or image.static_image
        ]

    @property
    def cover_image(self):
        return next(iter(self.gallery_images), None)

    @property
    def video_embed_url(self):
        return video_embed_url(self.video_url)

    @property
    def video_is_google_drive(self):
        return self.video_embed_url.startswith("https://drive.google.com/file/d/")


class ProjectImage(models.Model):
    project = models.ForeignKey(
        Project, related_name="images", on_delete=models.CASCADE
    )
    image = models.ImageField(
        upload_to="projects/gallery/",
        blank=True,
        null=True,
        help_text="Upload an image, or provide an image URL below.",
    )
    image_url = models.URLField(
        max_length=2048,
        blank=True,
        validators=[URLValidator(schemes=["https"])],
        help_text=(
            "Optional public HTTPS image URL, for example a GitHub screenshot asset."
        ),
    )
    static_image = models.CharField(
        max_length=255,
        blank=True,
        help_text=(
            "Optional committed screenshot path relative to static/, for example "
            "images/project-gallery/sample.jpg."
        ),
    )
    caption = models.CharField(max_length=150, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return f"Screenshot for {self.project.title}"


class ProjectVideo(models.Model):
    project = models.ForeignKey(
        Project, related_name="videos", on_delete=models.CASCADE
    )
    video_url = models.URLField(
        help_text=(
            "YouTube, Vimeo, Loom, or Google Drive video link. "
            "Drive files must allow anyone with the link to view. "
            "Unsupported hosts are shown as a link."
        ),
    )
    caption = models.CharField(max_length=150, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return self.caption or f"Video for {self.project.title}"

    @property
    def embed_url(self):
        return video_embed_url(self.video_url)

    @property
    def is_google_drive_video(self):
        return self.embed_url.startswith("https://drive.google.com/file/d/")


def video_embed_url(url):
    """Return a privacy-conscious embed URL for supported video providers."""
    from urllib.parse import parse_qs, urlparse

    if not url:
        return ""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    parts = [part for part in parsed.path.split("/") if part]

    if host == "youtu.be" and parts:
        video_id = parts[0]
        return f"https://www.youtube-nocookie.com/embed/{video_id}"
    if host in {"youtube.com", "m.youtube.com", "youtube-nocookie.com"}:
        if parts[:1] == ["watch"]:
            video_id = parse_qs(parsed.query).get("v", [""])[0]
            return f"https://www.youtube-nocookie.com/embed/{video_id}" if video_id else ""
        if len(parts) >= 2 and parts[0] in {"embed", "shorts"}:
            return f"https://www.youtube-nocookie.com/embed/{parts[1]}"
    if host in {"vimeo.com", "player.vimeo.com"}:
        video_id = parts[-1] if parts else ""
        if host == "player.vimeo.com" and len(parts) >= 2 and parts[-2] == "video":
            video_id = parts[-1]
        if video_id.isdigit():
            return f"https://player.vimeo.com/video/{video_id}"
    if host == "loom.com" and len(parts) >= 2\
        and parts[0] in {"share", "embed"}:
        return f"https://www.loom.com/embed/{parts[1]}"
    if host == "drive.google.com":
        file_id = ""
        if len(parts) >= 3 and parts[:2] == ["file", "d"]:
            file_id = parts[2]
        elif parts[:1] in (["open"], ["uc"]):
            file_id = parse_qs(parsed.query).get("id", [""])[0]
        if re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
            return f"https://drive.google.com/file/d/{file_id}/preview?hl=en"
    return ""
