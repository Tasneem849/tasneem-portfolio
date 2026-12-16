from uuid import uuid4

from django.db import models
from .validators import validate_pdf_file


CONTACT_MESSAGE_MAX_LENGTH = 5000


def randomized_qa_cv_upload_to(instance, filename):
    """Give each QA CV upload an unguessable Cloudinary object name."""
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else "pdf"
    return f"cv/qa-{uuid4().hex}.{suffix}"


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField(max_length=CONTACT_MESSAGE_MAX_LENGTH)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.email})"
    
class Profile(models.Model):
    display_name = models.CharField(
        max_length=150,
        default="Tasneem Mohamed Kamal",
        help_text="Name used across page titles, social previews, and the site footer.",
    )
    brand_mark = models.CharField(
        max_length=12,
        default="TMK",
        verbose_name="Short brand mark",
        help_text="Short text shown in the navigation and footer logo, for example TMK.",
    )
    title = models.CharField(
        max_length=100,
        help_text="Professional title shown on the homepage, browser tabs, and social previews.",
    )
    public_email = models.EmailField(
        default="tasneemmohamed2013@gmail.com",
        verbose_name="Public email",
        help_text="Shown on the site and used as the contact form notification recipient.",
    )
    phone = models.CharField(max_length=40, default="+20 112 361 1242")
    location = models.CharField(
        max_length=150,
        default="New Cairo, Egypt",
        blank=True,
    )
    github_url = models.URLField(
        default="https://github.com/Tasneem849",
        blank=True,
        verbose_name="GitHub profile URL",
    )
    linkedin_url = models.URLField(
        default="https://www.linkedin.com/in/tasneem-mohamed-7497a3197",
        blank=True,
        verbose_name="LinkedIn profile URL",
    )
    hero_greeting = models.CharField(
        max_length=120,
        default="Hi, I’m {name}.",
        help_text="The short homepage greeting. Use {name} to insert the display name automatically.",
    )
    hero_headline = models.CharField(
        max_length=160,
        default="I build useful web experiences.",
        help_text="The highlighted headline displayed below the greeting.",
    )
    hero_intro = models.TextField(
        default=(
            "I’m a Computer and Systems Engineering graduate who builds responsive web applications and backend services. "
            "I bring a testing mindset to APIs, integrations, and the details that make software dependable."
        ),
        help_text="The introduction displayed below the homepage headline.",
    )
    about_eyebrow = models.CharField(max_length=100, default="A little about me")
    about_heading = models.CharField(
        max_length=180,
        default="Engineering with care for the whole product.",
    )
    about_intro = models.TextField(
        default=(
            "My work spans frontend experiences, backend services, and software testing. "
            "I enjoy turning a feature into a complete flow: shaping the interface, connecting "
            "the data and APIs, and checking that the result behaves as expected."
        ),
    )
    skills_eyebrow = models.CharField(max_length=100, default="Tools I work with")
    skills_heading = models.CharField(max_length=160, default="Skills & Technologies")
    experience_eyebrow = models.CharField(max_length=100, default="My background")
    experience_heading = models.CharField(
        max_length=160,
        default="Experience & Education",
    )
    photo = models.ImageField(
        upload_to="profile/",
        blank=True,
        null=True,
        help_text="Optional profile photo shown on the homepage.",
    )
    cv = models.FileField(
        upload_to="cv/",
        blank=True,
        null=True,
        verbose_name="General CV (public)",
        validators=[validate_pdf_file],
        help_text="This PDF is the single CV linked on the public site. Keep your full-stack CV here.",
    )
    qa_cv = models.FileField(
        upload_to=randomized_qa_cv_upload_to,
        blank=True,
        null=True,
        verbose_name="QA CV (admin only)",
        validators=[validate_pdf_file],
        help_text=(
            "Optional tailored QA resume retained in Admin and not linked publicly. "
            "Uploads get a random storage name; the Cloudinary URL is still public."
        ),
    )
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @property
    def phone_uri(self):
        """Return a tel: friendly phone value while preserving a leading +."""
        return "".join(char for char in self.phone if char.isdigit() or char == "+")

    @property
    def personalized_hero_greeting(self):
        """Fill the optional display-name placeholder in the homepage greeting."""
        return self.hero_greeting.replace("{name}", self.display_name)
        
    def __str__(self):
        return f"{self.display_name} — {self.title}"


class AboutHighlight(models.Model):
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=250)
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first.",
    )

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = "About highlight"
        verbose_name_plural = "About highlights"

    def __str__(self):
        return self.title


class SkillGroup(models.Model):
    title = models.CharField(max_length=100)
    skills = models.TextField(
        help_text="Enter skills separated by commas or put each skill on a new line.",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first.",
    )

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = "Skill group"
        verbose_name_plural = "Skill groups"

    def __str__(self):
        return self.title


class Experience(models.Model):
    date_range = models.CharField(
        max_length=80,
        help_text="For example: Oct 2023 — Oct 2026.",
    )
    role = models.CharField(max_length=150)
    employment_type = models.CharField(
        max_length=80,
        blank=True,
        help_text="Optional, for example: Part-time or Contract.",
    )
    organization = models.CharField(max_length=150)
    description = models.TextField(max_length=1000)
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first.",
    )

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return f"{self.role} — {self.organization}"


class Education(models.Model):
    degree = models.CharField(max_length=150)
    field_of_study = models.CharField(max_length=150, blank=True)
    institution = models.CharField(max_length=150)
    graduation_date = models.CharField(
        max_length=80,
        blank=True,
        help_text="For example: January 2025 or Expected 2027.",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first.",
    )

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return f"{self.degree} — {self.institution}"
