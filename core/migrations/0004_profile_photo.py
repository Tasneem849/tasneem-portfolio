from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0003_profile_qa_cv"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="photo",
            field=models.ImageField(
                blank=True,
                help_text="Optional profile photo shown on the homepage.",
                null=True,
                upload_to="profile/",
            ),
        ),
    ]
