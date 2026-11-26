# `institutions` application

[← Back to the main documentation](../doc.md)

Institution management for Mosifra: creation of an institution together with the account of its manager, activation of that account, and display of the institution record.

## Contents

- [Overview](#overview)
- [Structure](#structure)
- [Models](#models)
- [Creation flow](#creation-flow)
- [Access rules](#access-rules)
- [URLs](#urls)
- [Services](#services)
- [Design choices](#design-choices)
- [Required configuration](#required-configuration)
- [Creating a CITEF account by hand](#creating-a-citef-account-by-hand)
- [Tests](#tests)

## Overview

Only a CITEF user can create an institution. The same form creates the institution and the account of its manager: a `User` with the `university` role and its `University` profile (see [the `accounts` documentation](../accounts/doc.md)). The manager then receives an email to choose a password and activate the account.

## Structure

| Path | Purpose |
|---|---|
| [models.py](../../apps/institutions/models.py) | `Institution` model |
| [forms/institution.py](../../apps/institutions/forms/institution.py) | institution and manager creation form |
| [services/institution_service.py](../../apps/institutions/services/institution_service.py) | creation of the manager account and the institution |
| [services/manager_activation_service.py](../../apps/institutions/services/manager_activation_service.py) | sending and reading of the activation link, activation of the account |
| [views/institution.py](../../apps/institutions/views/institution.py) | creation and detail views |
| [views/manager_activation.py](../../apps/institutions/views/manager_activation.py) | password choice view of the manager |
| [admin.py](../../apps/institutions/admin.py) | `Institution` in the Django admin |
| [tests/](../../apps/institutions/tests) | service and view tests |

The role check used by the views is `RoleRequiredMixin`, in [apps/accounts/mixins.py](../../apps/accounts/mixins.py).

## Models

| Model | Content |
|---|---|
| `Institution` | `name`, `website`, `country`, `city`, `address`, `manager`, `created_at`, `updated_at` |

- `manager` is a `OneToOneField` to `User`: `institution.manager` and `user.institution`. It is required.
- A manager cannot be deleted while their institution exists (`on_delete=PROTECT`).
- `website` holds the website given in the creation form. It is an empty string when not provided.
- `country` is a `CountryField` (`django-countries`) and stores the two-letter country code.
- Institutions are ordered by name.

## Creation flow

1. A CITEF user opens `institutions/create/` and fills in the organisation (name, website, country, city, address) and the manager (first name, last name, email).
2. The form refuses an email that is already used by an account.
3. In a single transaction, `InstitutionService` creates the inactive manager account without a usable password, its `University` profile and the `Institution` linked to it.
4. The view emails the activation link to the manager and redirects to the record of the institution. The link is valid for 7 days.
5. The manager opens `institutions/activate/<token>/` and chooses a password. The account is activated (`is_active` and `is_email_verified`) and the manager is redirected to the login page.

### Cases answered with a 404

- activation token invalid, altered or expired;
- account already activated (the link works only once);
- institution id that does not exist.

## Access rules

| Page | Anonymous | `citef` | `university` | `student`, `professional` |
|---|---|---|---|---|
| creation | login page | allowed | 403 | 403 |
| detail | login page | every institution | their own institution only, 403 otherwise | 403 |
| activation | allowed with a valid token | allowed with a valid token | allowed with a valid token | allowed with a valid token |

A 403 is answered by raising `PermissionDenied`: Django then displays `templates/403.html`.

## URLs

All routes belong to the `institutions` namespace and are mounted under `/institutions/`.

| Route | Name | Purpose |
|---|---|---|
| `create/` | `institutions:create` | creation of an institution and its manager |
| `<int:pk>/` | `institutions:detail` | record of an institution |
| `activate/<token>/` | `institutions:activate_manager` | password choice of a new manager |

## Services

| Service | Methods |
|---|---|
| `InstitutionService` | `create_institution` |
| `ManagerActivationService` | `send_activation`, `read_token`, `activate` |

- `create_institution` returns the created institution and never leaves a half-created institution or account.
- `read_token` returns `None` when the token is invalid or expired, or when the account is already activated.
- The validity of the activation link is set by the `MAX_AGE_SECONDS` constant of `ManagerActivationService`.

## Design choices

- **One form for the institution and its manager**: an institution always has a manager, so both are created together.
- **Signed tokens** (`django.core.signing`), as in `accounts`: nothing is stored in the database for the activation link.
- **`SetPasswordForm`** from Django for the password choice: it applies the password validators of the project.
- **Templates in memory for the tests**: the view tests use a `locmem` template loader (`TEST_TEMPLATES` in [tests/helpers.py](../../apps/institutions/tests/helpers.py)), so they do not depend on the HTML pages.

## Required configuration

- `apps.institutions` and `django_countries` in `INSTALLED_APPS`
- `path("institutions/", include("apps.institutions.urls"))` in [config/urls.py](../../config/urls.py)
- an `EMAIL_BACKEND`: in development, the console backend prints the activation email in the logs of the `web` container.

Templates expected by the views:

| Template | Context |
|---|---|
| `institutions/institution_create.html` | `form` |
| `institutions/institution_detail.html` | `institution` |
| `institutions/manager_activation.html` | `form` (`new_password1`, `new_password2`) |
| `403.html` | page displayed for a forbidden access |

## Creating a CITEF account by hand

There is no invitation for the `citef` role, so the first CITEF account is created in the shell:

```
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py shell
```

```python
from apps.accounts.models import Role, User

User.objects.create_user(
    username='citef@example.com',
    email='citef@example.com',
    password='choose-a-password',
    first_name='Citef',
    last_name='Admin',
    role=Role.CITEF,
    is_email_verified=True,
)
```

## Tests

```
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.institutions
```

| File | Covers |
|---|---|
| `test_create_view.py` | creation page: access rules, creation of the institution and the manager, activation email, refused data |
| `test_detail_view.py` | detail page: access rules, 404 |
| `test_manager_activation.py` | `ManagerActivationService` and the password choice page |

The role check itself is tested in [apps/accounts/tests/test_mixins.py](../../apps/accounts/tests/test_mixins.py).

[← Back to the main documentation](../doc.md)