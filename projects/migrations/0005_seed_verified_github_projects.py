from django.db import migrations


PROJECTS = [
    {
        "title": "Pinterest-Inspired Pinboard",
        "slug": "pinterest-inspired-pinboard",
        "summary": "A visual discovery app for publishing pins, organizing boards, and following creators.",
        "description": (
            "Built a full-stack visual discovery application with a React client and an Express and MongoDB API. "
            "The project models users, pins, boards, comments, and follows; the client supports sign-in, profiles, "
            "search, pin creation, and board views. ImageKit handles image delivery, with JWT-based authentication "
            "and a responsive React interface."
        ),
        "tech_stack": "React, Vite, TanStack Query, Zustand, Node.js, Express.js, MongoDB, Mongoose, JWT, ImageKit",
        "github_url": "https://github.com/Tasneem849/Pinterest-App",
        "featured": False,
        "order": 3,
    },
    {
        "title": "React Notes App",
        "slug": "react-notes-app",
        "summary": "A notes application with a React and TypeScript interface backed by a PostgreSQL API.",
        "description": (
            "Built a notes interface and API for creating, listing, editing, and deleting notes. The React and "
            "TypeScript client communicates with an Express API; Prisma maps the note model to PostgreSQL. "
            "The API validates note content and returns JSON responses for the client."
        ),
        "tech_stack": "React, TypeScript, Node.js, Express.js, Prisma, PostgreSQL",
        "github_url": "https://github.com/Tasneem849/React-Notes-App",
        "featured": False,
        "order": 4,
    },
    {
        "title": "Flask To-Do Tracker",
        "slug": "flask-todo-tracker",
        "summary": "A lightweight task tracker that saves to-do items and their priority level in MongoDB.",
        "description": (
            "Built a small server-rendered task tracker with Flask and PyMongo. Visitors can add tasks with a "
            "priority level and remove completed items; MongoDB stores the task records. The project demonstrates "
            "a Python web application connected to a document database."
        ),
        "tech_stack": "Python, Flask, MongoDB, PyMongo, HTML, CSS, JavaScript",
        "github_url": "https://github.com/Tasneem849/todo-flask-mongo",
        "featured": False,
        "order": 5,
    },
]


STRINGTOPIA_GALLERY = [
    (
        "https://github.com/user-attachments/assets/9676bae7-2644-4c64-bccb-0ec6c0df07f5",
        "Storefront home page",
    ),
    (
        "https://github.com/user-attachments/assets/97e8f039-a14c-4d52-a19b-422572912e57",
        "Admin sign-in screen",
    ),
    (
        "https://github.com/user-attachments/assets/aa94c556-9f18-433c-a7a1-8959aaf92b03",
        "Shopping cart page",
    ),
    (
        "https://github.com/user-attachments/assets/e6108cd3-0fa5-49be-bca7-a5643ae4706a",
        "Customer account form",
    ),
    (
        "https://github.com/user-attachments/assets/a746fd35-a29c-4b3e-b977-6a2252adfcf2",
        "Storefront loading state",
    ),
    (
        "https://github.com/user-attachments/assets/ee3dbfce-3b6f-4aec-838a-295b4b4eeb90",
        "Product variant selection",
    ),
]

PINTEREST_GALLERY = [
    "pin1.jfif",
    "pin3.jfif",
    "pin5.jfif",
    "pin7.PNG",
]


def seed_projects(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectImage = apps.get_model("projects", "ProjectImage")

    for values in PROJECTS:
        repository = values["github_url"]
        if not Project.objects.filter(github_url=repository).exists():
            Project.objects.create(**values)

    verified_demo_urls = {
        "https://github.com/Tasneem849/MERN-Chat-App": (
            "https://mern-chat-app-production-5252.up.railway.app/"
        ),
        "https://github.com/Tasneem849/MERN-Thinkboard-App": (
            "https://mern-thinkboard-app-production.up.railway.app/"
        ),
    }
    for repository, demo_url in verified_demo_urls.items():
        project = Project.objects.filter(github_url=repository).first()
        if project and not project.live_url:
            project.live_url = demo_url
            project.save(update_fields=["live_url"])

    stringtopia = Project.objects.filter(
        github_url="https://github.com/Tasneem849/Stringtopia-E-Commerce"
    ).first()
    if stringtopia and not ProjectImage.objects.filter(project=stringtopia).exists():
        ProjectImage.objects.bulk_create(
            [
                ProjectImage(
                    project=stringtopia,
                    image_url=image_url,
                    caption=caption,
                    order=order,
                )
                for order, (image_url, caption) in enumerate(STRINGTOPIA_GALLERY)
            ]
        )

    pinterest = Project.objects.filter(
        github_url="https://github.com/Tasneem849/Pinterest-App"
    ).first()
    if pinterest and not ProjectImage.objects.filter(project=pinterest).exists():
        ProjectImage.objects.bulk_create(
            [
                ProjectImage(
                    project=pinterest,
                    image_url=(
                        "https://raw.githubusercontent.com/Tasneem849/"
                        f"Pinterest-App/main/client/public/pins/{filename}"
                    ),
                    caption="Sample pin image",
                    order=order,
                )
                for order, filename in enumerate(PINTEREST_GALLERY)
            ]
        )


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0004_alter_projectimage_options_projectimage_image_url_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_projects, migrations.RunPython.noop),
    ]
