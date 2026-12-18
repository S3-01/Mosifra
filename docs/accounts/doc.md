# `accounts` application

[← Back to the main documentation](../doc.md)

Account management for Mosifra: user model, role profiles, login, administration area and invitation-based registration with email confirmation.

## Contents

- [Overview](#overview)
- [Structure](#structure)
- [Models](#models)
- [Login and administration](#login-and-administration)
- [Registration flow](#registration-flow)
- [URLs](#urls)
- [Services](#services)
- [Design choices](#design-choices)
- [Translations](#translations)
- [Required configuration](#required-configuration)
- [Generating an invitation link by hand](#generating-an-invitation-link-by-hand)
- [Tests](#tests)

## Overview

There are four roles, defined in [models/role.py](../../apps/accounts/models/role.py): `student`, `university`, `professional` and `citef`. A single `User` model holds the identity (email, password, role), and each registrable role has a profile linked with a one-to-one relation for its own data.

Nobody registers freely: an invitation link, sent to the invited person's email address, is required.

## Structure

| Path | Purpose |
|---|---|
| [models/role.py](../../apps/accounts/models/role.py) | available roles |
| [models/user.py](../../apps/accounts/models/user.py) | user model |
| [models/profiles/](../../apps/accounts/models/profiles) | `Student`, `University`, `Professional` and their abstract bases |
| [forms/login.py](../../apps/accounts/forms/login.py) | login form |
| [forms/registration.py](../../apps/accounts/forms/registration.py) | registration forms |
| [services/invitation_service.py](../../apps/accounts/services/invitation_service.py) | creation, sending and reading of invitations |
| [services/registration_service.py](../../apps/accounts/services/registration_service.py) | creation of the account and its profile |
| [services/email_verification_service.py](../../apps/accounts/services/email_verification_service.py) | sending and checking of the confirmation link |
| [views/login.py](../../apps/accounts/views/login.py) | login, home and logout |
| [views/administration.py](../../apps/accounts/views/administration.py) | administration dashboard and sections |
| [views/register.py](../../apps/accounts/views/register.py) | registration, verification and confirmation views |
| [templates/accounts/](../../apps/accounts/templates/accounts) | HTML pages |
| [tests/](../../apps/accounts/tests) | unit and view tests |

Each layer has one job: the form validates the input, the view checks the context of the request, the service writes to the database.

## Models

| Model | Content |
|---|---|
| `User` | UUID, unique email (account identifier), `role`, `is_email_verified` |
| `Student` | student profile, no specific field for now |
| `University` | `organisation_name`, `country`, `city`, `website` |
| `Professional` | `organisation_name`, `country`, `city`, `website` |

- Each profile is linked to its `User` by a `OneToOneField`. Navigation goes both ways: `user.student`, `user.university`, `user.professional` and `profile.user`.
- Deleting a `User` deletes its profile.
- `country` is a `CountryField` (django-countries): it stores a two-letter ISO code such as `FR`.
- `website` is optional and is an empty string when not provided.

## Login and administration

The login page is available at `/accounts/login/` and accepts the user's email and password. Inactive accounts cannot log in. “Remember me” keeps the session for two days; otherwise, the session expires when the browser is closed. Successful login redirects to `/accounts/home/`. Logout is available at `/accounts/logout/`.

The dashboard and the sections for students, companies, internships, applications, notifications and support are reserved to CITEF users (`RoleRequiredMixin`): an anonymous user is sent to the login page and any other role gets a 403. The dashboard welcomes the current user; the other sections currently show placeholder pages.

### Navigation

The navigation bar is defined in [templates/base.html](../../templates/base.html) and is only displayed to authenticated users. Its links depend on the role of the user:

| Role | Links |
|---|---|
| `citef` | Dashboard, Institutions, Students, Companies, Internships, Applications, Notifications, Support |
| `university` | Dashboard (home page), Institution profile (when the user manages one), Cohorts (`academic:cohort-list`), Applications, Notifications |
| `student` | Internship catalogue, My applications |
| `professional` | Dashboard (home page), Internships, Applications, Notifications |

Every authenticated user also gets the My profile link (`accounts:user_profile`) and the Log out link. A user without a role, such as a superuser created with `createsuperuser`, only gets these two. The language selector is displayed on every page, above the navigation bar.

The links to pages that do not exist yet open a placeholder page reserved to the role: `accounts:university_section` for universities, `accounts:student_section` for students and `accounts:professional_section` for professionals. They reuse the template of `accounts:admin_section`. When a feature is implemented, its link points to the real page instead.

To change the menu of a role, edit its branch of the `{% if user.role == ... %}` block in `base.html`.

## Registration flow

1. An authorised person calls `InvitationService.send_invitation(request, email, role)`. A signed link holding the email and the role is sent by email. It is valid for 7 days.
2. The invited person opens `register/<role>/<token>/`. The view reads the token and displays the form of the role, with the email shown but not editable.
3. On submission, the form validates the first name, the last name and the password. University and professional registration forms also collect organisation name, country, city and an optional website. The service creates the inactive `User` and its profile in a single transaction.
4. The view sends the confirmation link and redirects to `verify-email/`.
5. Clicking `confirm-email/<token>/` activates the account (`is_active` and `is_email_verified`) and redirects to the login page. The link is valid for 30 minutes.

An unconfirmed account stays inactive.

### Cases answered with a 404

- invitation token invalid, altered or expired;
- token role different from the role of the page (a student link does not work on the university page);
- email already used by an account;
- confirmation token invalid or expired, or user deleted in the meantime.

## URLs

All routes belong to the `accounts` namespace and are mounted under `/accounts/`.

| Route | Name | Purpose |
|---|---|---|
| `login/` | `accounts:login` | login page |
| `home/` | `accounts:home` | authenticated user's home page |
| `dashboard/` | `accounts:dashboard` | administration dashboard |
| `admin-section/<section_name>/` | `accounts:admin_section` | administration placeholder section |
| `student-section/<section_name>/` | `accounts:student_section` | student placeholder section |
| `university-section/<section_name>/` | `accounts:university_section` | university placeholder section |
| `professional-section/<section_name>/` | `accounts:professional_section` | professional placeholder section |
| `logout/` | `accounts:logout` | logout confirmation and action |
| `register/student/<token>/` | `accounts:register_student` | student registration |
| `register/university/<token>/` | `accounts:register_university` | university registration |
| `register/professional/<token>/` | `accounts:register_professional` | professional registration |
| `verify-email/` | `accounts:verify_email` | "check your mailbox" page |
| `confirm-email/<token>/` | `accounts:confirm_email` | target of the confirmation link |

## Services

| Service | Methods |
|---|---|
| `InvitationService` | `build_token`, `read_token`, `build_url`, `send_invitation` |
| `RegistrationService` | `register_student`, `register_university`, `register_professional` |
| `EmailVerificationService` | `send_verification`, `confirm` |

- `build_url` and `send_invitation` raise a `ValueError` for a role without a registration page (`citef`).
- `read_token` and `confirm` return `None` when the token is invalid or expired.
- The `RegistrationService` methods raise an `IntegrityError` when the email already exists, and never leave a half-created account.
- The validity of the links is set by the `MAX_AGE_SECONDS` constant of `InvitationService` and `EmailVerificationService`.

## Design choices

- **Signed tokens** (`django.core.signing`): nothing is stored in the database for invitations or confirmations, and the signature handles the expiration.
- **Role and email outside the form**: they come from the token, so the user cannot change them when submitting.
- **Services**: the business logic lives outside the views, so it can be tested without going through HTTP.

## Translations

Every user-facing text of the application is translatable:

| Texts | Where they are written |
|---|---|
| form labels and validation messages | [forms/registration.py](../../apps/accounts/forms/registration.py) |
| subjects and bodies of the emails | the invitation and email verification services |
| page texts | the templates in [templates/accounts/](../../apps/accounts/templates/accounts) |
| labels of the language selector | [language_selector.html](../../apps/accounts/templates/accounts/language_selector.html) |

The translations are not stored in the application: they live in the shared `language/` folder at the root of the project. See [Internationalisation](../doc.md#internationalisation) in the main documentation to add or update a translation.

## Required configuration

- `AUTH_USER_MODEL = 'accounts.User'`
- `django_countries` and `apps.accounts` in `INSTALLED_APPS`
- `LOCALE_PATHS`, `LocaleMiddleware` and the `i18n/` route of the language selector, see [Internationalisation](../doc.md#internationalisation)
- an `EMAIL_BACKEND`: in development, the console backend prints the emails in the logs of the `web` container.

## Generating an invitation link by hand

```
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py shell
```

```python
from django.test import RequestFactory
from apps.accounts.models import Role
from apps.accounts.services.invitation_service import InvitationService

request = RequestFactory().get('/', HTTP_HOST='localhost:8000')
InvitationService.build_url(request, 'invited@example.com', Role.STUDENT)
```

## Tests

```
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.accounts
```

| File | Covers |
|---|---|
| `test_models.py` | uniqueness of the email and the UUID, cascade deletion, single profile, role |
| `test_forms.py` | validation of the registration forms |
| `test_invitation_service.py` | `InvitationService` |
| `test_registration.py` | `RegistrationService` |
| `test_email_verification_service.py` | `EmailVerificationService` |
| `test_authentication.py` | login, session expiry and redirects |
| `test_views.py` | registration, verification and confirmation pages |
| `test_navigation.py` | links of the navigation bar for each role, access to the administration, student, university and professional pages |

[← Back to the main documentation](../doc.md)
