from django.db import migrations


PROJECTS = [
    {
        "title": "Stringtopia",
        "slug": "stringtopia-e-commerce",
        "summary": "A full-stack storefront for handmade crochet, designed for EGP pricing, local delivery, and pickup in Egypt.",
        "description": (
            "Built a customer-focused storefront with product search, category and price filters, sorting, pagination, "
            "sale prices, selectable variants, and image galleries. Customers can check out as guests or create accounts, "
            "save favorites, track orders, and use delivery or pickup. The admin workspace supports catalog, stock, "
            "orders, promotions, and reporting. Payment options include cash on delivery, InstaPay, and Paymob, "
            "depending on the store's active configuration."
        ),
        "tech_stack": "Next.js, React, Tailwind CSS, Node.js, Express.js, MongoDB, Mongoose, Cloudinary, Paymob",
        "live_url": "https://stringtopia-demo-storefront.vercel.app/",
        "github_url": "https://github.com/Tasneem849/Stringtopia-E-Commerce",
        "featured": True,
        "order": 0,
    },
    {
        "title": "Real-Time Chat Application",
        "slug": "mern-chat-app",
        "summary": "A MERN chat app pairing a React interface with Socket.IO for real-time messaging and persistent history.",
        "description": (
            "Built a full-stack messaging application with low-latency, bidirectional communication. RESTful APIs and "
            "MongoDB schemas support user management and persistent chat history."
        ),
        "tech_stack": "MongoDB, Express.js, React, Node.js, Socket.IO, REST APIs",
        "live_url": "",
        "github_url": "https://github.com/Tasneem849/MERN-Chat-App",
        "featured": True,
        "order": 1,
    },
    {
        "title": "Thinkboard Notes App",
        "slug": "mern-thinkboard-app",
        "summary": "A responsive notes and idea organizer with create, edit, organize, and delete workflows.",
        "description": (
            "Developed a full-stack CRUD application with a responsive React interface connected to a Node.js and "
            "Express REST API. API endpoints were exercised with Postman using GET, POST, PUT, and DELETE requests."
        ),
        "tech_stack": "MongoDB, Express.js, React, Node.js, REST APIs, Postman",
        "live_url": "",
        "github_url": "https://github.com/Tasneem849/MERN-Thinkboard-App",
        "featured": True,
        "order": 2,
    },
]


def seed_projects(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    for values in PROJECTS:
        repository = values["github_url"]
        project = Project.objects.filter(github_url=repository).order_by("pk").first()
        if project is None:
            Project.objects.create(**values)
            continue
        for field, value in values.items():
            setattr(project, field, value)
        project.save()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0002_project_video_url_projectimage"),
    ]

    operations = [
        migrations.RunPython(seed_projects, migrations.RunPython.noop),
    ]
