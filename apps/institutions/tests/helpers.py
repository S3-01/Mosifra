from apps.accounts.models import Role, User
from apps.institutions.models import Institution

PASSWORD = 'S3cure-Passw0rd!xyz'

TEST_TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'OPTIONS': {
            'loaders': [
                (
                    'django.template.loaders.locmem.Loader',
                    {
                        'institutions/institution_detail.html': '{{ institution.name }}',
                        'institutions/institution_create.html': '{{ form.errors }}',
                        'institutions/institution_edit.html': '{{ form.errors }}',
                        'institutions/manager_activation.html': '{{ form.errors }}',
                    },
                ),
            ],
        },
    },
]


def create_user(email, role):
    return User.objects.create_user(
        username=email,
        email=email,
        password=PASSWORD,
        first_name='Test',
        last_name='User',
        role=role,
        is_active=True,
    )


def create_institution(name, manager):
    return Institution.objects.create(
        name=name,
        website='https://institution.org',
        country='FR',
        city='Paris',
        address='1 Test Street',
        manager=manager,
    )