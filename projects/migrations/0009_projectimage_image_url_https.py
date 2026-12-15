from django.core.validators import URLValidator
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0008_embed_google_drive_videos"),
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
                validators=[URLValidator(schemes=["https"])],
            ),
        ),
    ]
