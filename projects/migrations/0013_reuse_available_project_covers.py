from django.db import migrations


PIN_IMAGE_PATHS = {
    "pin1.jfif": "images/project-gallery/pinterest-pin-01.jpg",
    "pin3.jfif": "images/project-gallery/pinterest-pin-03.jpg",
    "pin5.jfif": "images/project-gallery/pinterest-pin-05.jpg",
    "pin7.PNG": "images/project-gallery/pinterest-pin-07.jpg",
}


def reuse_available_covers(apps, schema_editor):
    ProjectImage = apps.get_model("projects", "ProjectImage")
    database = schema_editor.connection.alias

    ProjectImage.objects.using(database).filter(
        project__slug="tasneem-portfolio",
        caption="Portfolio website with projects and profile sections",
    ).update(static_image="images/og-portfolio.png")

    # No VBOS cover file exists in the repository. Clear the seeded path so
    # cards use their initials fallback instead of requesting a missing image.
    ProjectImage.objects.using(database).filter(
        project__slug="volleyball-operating-system",
        caption="VBOS volleyball team management desktop app",
    ).update(static_image="")

    pinterest_images = ProjectImage.objects.using(database).filter(
        project__slug="pinterest-inspired-pinboard",
        image_url__startswith=(
            "https://raw.githubusercontent.com/Tasneem849/"
            "Pinterest-App/main/client/public/pins/"
        ),
    )
    for image in pinterest_images:
        filename = image.image_url.rsplit("/", 1)[-1]
        static_path = PIN_IMAGE_PATHS.get(filename)
        if static_path:
            image.static_image = static_path
            image.image_url = ""
            image.order = list(PIN_IMAGE_PATHS).index(filename)
            image.save(
                using=database,
                update_fields=["static_image", "image_url", "order"],
            )

    # Discard the generated broken-asset screenshot row; the original pin
    # images above are the project's available cover and gallery content.
    ProjectImage.objects.using(database).filter(
        project__slug="pinterest-inspired-pinboard",
        caption="Pinterest-inspired pinboard interface",
        static_image__startswith="images/project-gallery/pinterest-",
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0012_feature_portfolio_and_seed_screenshots"),
    ]

    operations = [
        migrations.RunPython(
            reuse_available_covers,
            migrations.RunPython.noop,
        ),
    ]
