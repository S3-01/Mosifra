from django.db import migrations


def create_institutions_from_universities(apps, schema_editor):
    Institution = apps.get_model("institutions", "Institution")
    University = apps.get_model("accounts", "University")

    for university in University.objects.all().iterator():
        Institution.objects.get_or_create(
            name=university.organisation_name,
            defaults={
                "domain": university.website,
                "address": f"{university.city}, {university.country}",
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_rename_organization_name_professional_organisation_name_and_more"),
        ("institutions", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            create_institutions_from_universities,
            migrations.RunPython.noop,
        ),
    ]
