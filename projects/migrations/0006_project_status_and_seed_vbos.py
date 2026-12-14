from django.db import migrations, models


GITHUB_URL = "https://github.com/Tasneem849/volleyball-team-manager"


def seed_vbos(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    project, created = Project.objects.get_or_create(
        github_url=GITHUB_URL,
        defaults={
            "title": "VBOS — Volleyball Operating System",
            "slug": "volleyball-operating-system",
            "summary": (
                "A Windows desktop app for managing a volleyball roster, with "
                "training and player-development workflows planned."
            ),
            "description": (
                "VBOS (Volleyball Operating System) is a Windows desktop "
                "application for organizing a volleyball team. It is being "
                "developed incrementally, starting with player roster and "
                "management features.\n\n"
                "The current player-management screen supports viewing and "
                "searching the roster; adding and editing player details such "
                "as position, jersey number, birth date, and join date; "
                "activating or deactivating players; showing roster counts; "
                "and validating required names, future birth dates, date "
                "order, and duplicate jersey numbers among active players.\n\n"
                "The codebase also includes data models and service-layer "
                "foundations for training slots, practices, attendance, "
                "drills, and skill assessments. Most of those workflows are "
                "not yet available through the application interface. The "
                "project is under active development."
            ),
            "tech_stack": (
                "C#, WPF, .NET 10, Entity Framework Core 10, SQLite"
            ),
            "status": "in_development",
            "featured": False,
            "order": 6,
        },
    )
    if not created and not project.status:
        project.status = "in_development"
        project.save(update_fields=["status"])


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0005_seed_verified_github_projects"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="status",
            field=models.CharField(
                blank=True,
                choices=[
                    ("", "Not specified"),
                    ("in_development", "In development"),
                    ("completed", "Completed"),
                ],
                default="",
                help_text="Optional project status shown on project cards and detail pages.",
                max_length=20,
            ),
        ),
        migrations.RunPython(seed_vbos, migrations.RunPython.noop),
    ]
