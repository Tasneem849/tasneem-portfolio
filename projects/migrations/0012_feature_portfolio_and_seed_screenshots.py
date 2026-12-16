from django.db import migrations


PROJECT_SCREENSHOTS = {
    "stringtopia-e-commerce": (
        "images/project-gallery/stringtopia-e-commerce-01.jpg",
        "Stringtopia handmade crochet storefront",
    ),
    "mern-chat-app": (
        "images/project-gallery/mern-chat-app-01.jpg",
        "Real-time chat application interface",
    ),
    "mern-thinkboard-app": (
        "images/project-gallery/mern-thinkboard-app-01.jpg",
        "Thinkboard notes dashboard",
    ),
    "react-notes-app": (
        "images/project-gallery/react-notes-app-01.jpg",
        "React notes application interface",
    ),
    "flask-todo-tracker": (
        "images/project-gallery/flask-todo-tracker-01.jpg",
        "Flask to-do tracker interface",
    ),
    "tasneem-portfolio": (
        "images/og-portfolio.png",
        "Portfolio website with projects and profile sections",
    ),
}


def add_portfolio_and_gallery_images(apps, schema_editor):
    database = schema_editor.connection.alias
    Project = apps.get_model("projects", "Project")
    ProjectImage = apps.get_model("projects", "ProjectImage")

    portfolio, _ = Project.objects.using(database).update_or_create(
        slug="tasneem-portfolio",
        defaults={
            "title": "Portfolio Website",
            "summary": (
                "A Django portfolio managed through Admin, with responsive project "
                "pages and automated browser checks."
            ),
            "description": (
                "A full-stack portfolio built with Django and a content workflow "
                "that lets the owner manage profile details, experience, skills, "
                "featured projects, galleries, and video links from Admin. The site "
                "includes a contact form with validation and rate limiting, "
                "responsive navigation, theme switching, Cloudinary media support, "
                "security headers, and automated Django and Playwright coverage in "
                "GitHub Actions."
            ),
            "tech_stack": (
                "Python, Django, SQLite, Playwright, GitHub Actions, WhiteNoise, "
                "Cloudinary"
            ),
            "github_url": "https://github.com/Tasneem849/tasneem-portfolio",
            "live_url": "",
            "demo_credentials": "",
            "status": "completed",
            "featured": True,
            "order": 5,
        },
    )

    for slug, (static_path, caption) in PROJECT_SCREENSHOTS.items():
        project = portfolio if slug == "tasneem-portfolio" else (
            Project.objects.using(database).filter(slug=slug).first()
        )
        if project is None:
            continue
        image = ProjectImage.objects.using(database).filter(
            project_id=project.pk,
            caption=caption,
        ).first()
        if image is None:
            ProjectImage.objects.using(database).create(
                project_id=project.pk,
                static_image=static_path,
                caption=caption,
                order=0,
            )
        elif image.static_image != static_path:
            image.static_image = static_path
            image.save(using=database, update_fields=["static_image"])


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0011_projectimage_static_image"),
    ]

    operations = [
        migrations.RunPython(
            add_portfolio_and_gallery_images,
            migrations.RunPython.noop,
        ),
    ]
