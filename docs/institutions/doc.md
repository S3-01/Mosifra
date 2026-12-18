# `institutions` application

[← Back to the main documentation](../doc.md)

Institution management for Mosifra: creation of an institution together with the account of its manager, activation of that account, display and edition of the institution record and an authenticated list of the institutions.

## Contents

- [Overview](#overview)
- [Structure](#structure)
- [Models](#models)
- [Creation flow](#creation-flow)
- [Edition](#edition)
- [Institution list](#institution-list)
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
| [models/institution.py](../../apps/institutions/models/institution.py) | `Institution` model |
| [forms/institution.py](../../apps/institutions/forms/institution.py) | institution and manager creation form, institution update form |
| [services/institution_service.py](../../apps/institutions/services/institution_service.py) | creation of the manager account and the institution |
| [services/manager_activation_service.py](../../apps/institutions/services/manager_activation_service.py) | sending and reading of the activation link, activation of the account |
| [views/institution.py](../../apps/institutions/views/institution.py) | list, creation, detail and edition views |
| [views/manager_activation.py](../../apps/institutions/views/manager_activation.py) | password choice view of the manager |
| [admin/__init__.py](../../apps/institutions/admin/__init__.py) | `Institution` in the Django admin |
| [migrations/](../../apps/institutions/migrations) | schema and data migrations |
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

### Migrations

| Migration | Purpose |
|---|---|
| `0001_initial` | `Institution` with `name`, `domain` and `address` |
| `0002_import_existing_universities` | creates one institution for each existing university profile |
| `0003_institution_website_country_city_manager` | renames `domain` to `website`, adds `country`, `city`, `created_at`, `updated_at` and an optional `manager` |
| `0004_fill_institution_managers` | gives each imported institution its manager, country and city from the university profile with the same organisation name |
| `0005_institution_manager_required` | makes `manager` required |

`0004` stops with an error when an institution has no university profile with the same name, so no institution is deleted silently.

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

## Edition

The record of an institution has an “Edit” link to `institutions/<id>/edit/`. The form changes the organisation fields only (name, website, country, city, address): the manager and their email cannot be changed there. After saving, the user goes back to the record.

In the same transaction, the new name, country, city and website are copied to the `University` profile of the manager, so the list does not show an outdated profile. For that reason the name is limited to 200 characters, the size of `University.organisation_name`. A legacy manager without a university profile is left as is.

## Institution list

The page at `/institutions/` displays each institution's name, its linked university profile and website, country, city, website, address and manager contact. The institution and university profile names link to the institution detail page for CITEF and university users, who are allowed to open it. If a legacy manager has no university profile, the list displays “Not available.” A CITEF user can also open the creation form from this page. Login is required to view the page.

The shared navigation bar links to this page for CITEF users; see [Navigation](../accounts/doc.md#navigation) in the `accounts` documentation. The public home page includes the language selector separately. Changing language returns the user to the page they were viewing.

## Access rules

| Page | Anonymous | `citef` | `university` | `student`, `professional` |
|---|---|---|---|---|
| list | login page | allowed | allowed | allowed |
| creation | login page | allowed | 403 | 403 |
| detail | login page | every institution | their own institution only, 403 otherwise | 403 |
| edition | login page | every institution | their own institution only, 403 otherwise | 403 |
| activation | allowed with a valid token | allowed with a valid token | allowed with a valid token | allowed with a valid token |

A 403 is answered by raising `PermissionDenied`: Django then displays `templates/403.html`.

## URLs

All routes belong to the `institutions` namespace and are mounted under `/institutions/`.

| Route | Name | Purpose |
|---|---|---|
| `` | `institutions:list` | list of the institutions |
| `create/` | `institutions:create` | creation of an institution and its manager |
| `<int:pk>/` | `institutions:detail` | record of an institution |
| `<int:pk>/edit/` | `institutions:edit` | edition of an institution |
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
- **One access check for the record and its edition**: `InstitutionAccessMixin` holds the role and ownership check used by the detail and edition pages.
- **`SetPasswordForm`** from Django for the password choice: it applies the password validators of the project.
- **Templates in memory for most view tests**: the view tests use a `locmem` template loader (`TEST_TEMPLATES` in [tests/helpers.py](../../apps/institutions/tests/helpers.py)), so they do not depend on the HTML pages. `test_templates.py` renders the real templates.
- **Translations**: the texts of the pages and of the activation email go through the translation system of the project (see the `language/` folder).

## Required configuration

- `apps.institutions` and `django_countries` in `INSTALLED_APPS`
- `path("institutions/", include("apps.institutions.urls"))` in [config/urls.py](../../config/urls.py)
- an `EMAIL_BACKEND`: in development, the console backend prints the activation email in the logs of the `web` container.

Templates expected by the views:

| Template | Context |
|---|---|
| `institutions/institution_list.html` | `institutions` |
| `institutions/institution_create.html` | `form` |
| `institutions/institution_detail.html` | `institution` |
| `institutions/institution_edit.html` | `form`, `institution` |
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
| `test_update_view.py` | edition page: access rules, update of the institution and of the university profile, refused data, 404 |
| `test_manager_activation.py` | `ManagerActivationService` and the password choice page |
| `test_institution.py` | institution list page |
| `test_templates.py` | the real templates of the institution pages and the 403 page |

The role check itself is tested in [apps/accounts/tests/test_mixins.py](../../apps/accounts/tests/test_mixins.py).

[← Back to the main documentation](../doc.md)
