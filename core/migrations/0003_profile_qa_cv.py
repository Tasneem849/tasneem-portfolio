from django.db import migrations, models


def add_resume_links(apps, schema_editor):
    Profile = apps.get_model("core", "Profile")
    Profile.objects.update_or_create(
        pk=1,
        defaults={
            "title": "Junior Full-Stack Software Developer",
            "cv": "cv/Tasneem_Mohamed_Kamal_FullStack_CV.pdf",
            "qa_cv": "cv/Tasneem_Mohamed_Kamal_QA_Software_Test_Engineer_CV.pdf",
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_profile"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="qa_cv",
            field=models.FileField(
                blank=True,
                help_text="Optional software QA / test engineering resume.",
                null=True,
                upload_to="cv/",
            ),
        ),
        migrations.RunPython(add_resume_links, migrations.RunPython.noop),
    ]
