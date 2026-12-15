from django.db import migrations


def fill_managers_from_universities(apps, schema_editor):
    """
    Give each institution without manager the user of the university profile with the
    same name, and copy the country and city of that profile.

    :param apps: registry of the historical models.
    :param schema_editor: schema editor of the migration.
    :raises RuntimeError: if an institution has no university profile with its name,
        nothing is deleted in that case.
    """
    Institution = apps.get_model('institutions', 'Institution')
    University = apps.get_model('accounts', 'University')

    without_university = []
    for institution in Institution.objects.filter(manager__isnull=True):
        university = University.objects.filter(organisation_name=institution.name).first()
        if university is None:
            without_university.append(institution.name)
            continue
        institution.manager = university.user
        institution.country = str(university.country)
        institution.city = university.city
        institution.save()

    if without_university:
        raise RuntimeError(
            'These institutions have no university account to be their manager: '
            + ', '.join(without_university)
        )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_rename_organization_name_professional_organisation_name_and_more'),
        ('institutions', '0003_institution_website_country_city_manager'),
    ]

    operations = [
        migrations.RunPython(fill_managers_from_universities, migrations.RunPython.noop),
    ]
