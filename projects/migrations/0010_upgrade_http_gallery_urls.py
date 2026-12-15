from django.core.validators import URLValidator
from django.db import migrations, models


def upgrade_http_gallery_urls(apps, schema_editor):
    ProjectImage = apps.get_model("projects", "ProjectImage")
    database = schema_editor.connection.alias

    images = ProjectImage.objects.using(database).exclude(image_url="")
    for image in images.iterator():
        if image.image_url.lower().startswith("http://"):
            image.image_url = "https://" + image.image_url[7:]
            image.save(update_fields=["image_url"], using=database)


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0009_projectimage_image_url_https"),
    ]

    operations = [
        migrations.AlterField(
            model_name="projectimage",
            name="image_url",
            field=models.URLField(
                blank=True,
                help_text=(
                    "Optional public HTTPS image URL, for example a GitHub screenshot asset."
                ),
                max_length=2048,
                validators=[URLValidator(schemes=["https"])],
            ),
        ),
        migrations.RunPython(
            upgrade_http_gallery_urls,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
