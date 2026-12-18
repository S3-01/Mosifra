# `academic` application

[← Back to the main documentation](../doc.md)

Academic management for Mosifra: university cohorts, their student lists, student imports from manual entries or CSV files, and account activation or deactivation.

## Contents

- [Overview](#overview)
- [Structure](#structure)
- [Models](#models)
- [Cohort management](#cohort-management)
- [Student management](#student-management)
- [Access rules](#access-rules)
- [URLs](#urls)
- [Services](#services)
- [Design choices](#design-choices)
- [Translations](#translations)
- [Required configuration](#required-configuration)
- [CSV format](#csv-format)
- [Tests](#tests)

## Overview

The `academic` application lets a university manage its cohorts and the students attached to each cohort.

A cohort belongs to one `University` profile. A student entry stores the student's first name, last name and email address. It can optionally be linked to an account (`User`). When an imported student does not yet have an account, the application can send an invitation through `InvitationService`, provided that the import is called with the current request.

The application provides:

- a list of the university's cohorts;
- creation, update and deletion of a cohort;
- a cohort detail page with its students and account statuses;
- addition of students manually or through a CSV file;
- a preview before confirming an import;
- activation and deactivation of linked student accounts;
- removal of a student from a cohort.

## Structure

| Path | Purpose |
|---|---|
| [models/cohort.py](../../apps/academic/models/cohort.py) | `Cohort` model |
| [models/cohort_student.py](../../apps/academic/models/cohort_student.py) | `CohortStudent` model and account status |
| [forms/cohort.py](../../apps/academic/forms/cohort.py) | cohort form, including optional CSV upload |
| [forms/cohort_student.py](../../apps/academic/forms/cohort_student.py) | student form, manual formset and CSV upload form |
| [services/cohort_service.py](../../apps/academic/services/cohort_service.py) | cohort retrieval, creation, update and deletion |
| [services/student_import_service.py](../../apps/academic/services/student_import_service.py) | student listing, CSV parsing, preview, import and account status operations |
| [views/cohort.py](../../apps/academic/views/cohort.py) | cohort list, creation, update, deletion and account status actions |
| [views/cohort_student.py](../../apps/academic/views/cohort_student.py) | cohort detail, student addition and removal |
| [urls.py](../../apps/academic/urls.py) | application URL patterns |
| [templates/academic/](../../apps/academic/templates/academic) | cohort and student pages |
| [tests/](../../apps/academic/tests) | application tests |

The application follows the project layers: forms validate submitted data, views handle the request and access context, and services implement the business operations.

## Models

| Model | Content |
|---|---|
| `Cohort` | UUID, `name`, `start_year`, `end_year`, `created_at`, `updated_at`, `university` |
| `CohortStudent` | UUID, `first_name`, `last_name`, `email`, optional `user`, `cohort`, `created_at` |

### `Cohort`

- A cohort belongs to one `University` through a `ForeignKey` with the reverse name `cohorts`.
- Deleting the university profile deletes its cohorts (`on_delete=CASCADE`).
- The name must be unique for a given university. Two different universities may use the same cohort name.
- The end year cannot be earlier than the start year; this is checked by `clean()`.
- Cohorts are ordered by descending `start_year`, then by `name`.
- The primary key is a UUID.

### `CohortStudent`

- A student entry belongs to one cohort through the reverse name `students`.
- The email must be unique within its cohort. The same email may appear in another cohort.
- `user` is an optional `ForeignKey` to `accounts.User`. If the account is deleted, the student entry is kept and its `user` becomes `NULL`.
- Students are listed by last name, then first name.

The `account_status` property returns one of the following `AccountStatus` values:

| Value | Meaning |
|---|---|
| `PENDING` | no linked account, or a linked account without a deactivation reason and currently inactive |
| `ACTIVE` | a linked account is active |
| `DEACTIVATED` | a linked account is inactive and has a deactivation reason |

## Cohort management

The cohort list is scoped to the university profile of the authenticated user. A university can create a cohort by providing its name, start year and end year. It can also optionally upload a CSV file containing students.

Creation and update use a preview-and-confirm flow:

1. The university submits the cohort fields and, optionally, a CSV file.
2. The application validates the cohort form and parses the CSV.
3. A preview is stored in the user's session. It separates valid students, invalid rows, duplicates and students already present in the cohort.
4. The university can remove entries from the preview.
5. On confirmation, the cohort is created or updated and the valid students are imported.

The creation flow creates the cohort and imports its students in the same service transaction. The update flow updates the cohort and imports students in a transaction.

A cohort can be deleted from its confirmation page. Its student entries are deleted through the `CohortStudent.cohort` cascade relation.

## Student management

### Viewing and adding students

The cohort detail page displays the cohort years and the students attached to it. Each row displays the student's first name, last name, email and account status.

The add-students page accepts manual student entries and/or a CSV file. It validates the submitted data and displays an import preview before confirmation.

During import:

- email addresses are stripped and converted to lowercase;
- a matching existing student account is linked to the cohort entry;
- an email already associated with a non-student account is rejected;
- an inactive account deactivated because of cohort removal can be reactivated automatically;
- an account deactivated for another reason is not reactivated automatically;
- when there is no matching account, an invitation is queued if a request was supplied to `import_students`.

Invitation sending is delegated to `InvitationService.send_invitation(request, email, Role.STUDENT)`. The email is scheduled with `transaction.on_commit`, so it is sent only after the database transaction commits.

### Account activation and deactivation

The university can deactivate an active linked student account or reactivate a deactivated one from the cohort detail page.

- Deactivation sets `is_active` to `False`, records `ADMINISTRATIVE` as the deactivation reason and stores `deactivated_at`.
- Reactivation sets `is_active` to `True` and clears `deactivation_reason`, `deactivated_at` and `scheduled_deletion_at`.
- An account cannot be activated or deactivated through these actions if the student entry has no linked account.
- Repeating an action that is already in effect raises a validation error.

### Removing a student

Removing a student deletes the `CohortStudent` entry.

If the linked account has no other cohort entries and was not administratively deactivated, the account is deactivated with the `COHORT_REMOVAL` reason and a deletion date is scheduled six months later. If the account is linked to another cohort, it remains active. An administratively deactivated account is not overwritten by cohort removal.

Removing a student is therefore different from administratively deactivating their account.

## Access rules

The academic views use `UniversityRequiredMixin`, which requires an authenticated user with a related `University` profile.

| Page or action | Anonymous | User with university profile | Other authenticated users |
|---|---|---|---|
| cohort list | login required | allowed; own cohorts only | denied |
| create cohort | login required | allowed | denied |
| update or delete cohort | login required | own cohort only | denied |
| cohort detail | login required | own cohort only | denied |
| add or remove a student | login required | own cohort only | denied |
| activate or deactivate a student account | login required | own cohort only | denied |

A cohort belonging to another university is not returned by `CohortService.get_cohort`; the views translate this missing object into a 404 response.

## URLs

The application namespace is `academic`. The routes are:

| Route | Name | Purpose |
|---|---|---|
| `cohorts/` | `academic:cohort-list` | list the university's cohorts |
| `cohorts/create/` | `academic:cohort-create` | create a cohort and optionally import students |
| `cohorts/<uuid:pk>/` | `academic:cohort-detail` | display a cohort and its students |
| `cohorts/<uuid:pk>/update/` | `academic:cohort-update` | update a cohort and optionally import students |
| `cohorts/<uuid:pk>/delete/` | `academic:cohort-delete` | delete a cohort |
| `cohorts/<uuid:cohort_pk>/students/add/` | `academic:cohort-student-create` | add students to a cohort |
| `cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/delete/` | `academic:cohort-student-delete` | remove a student entry |
| `cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/deactivate/` | `academic:cohort-student-deactivate` | deactivate the linked account |
| `cohorts/<uuid:cohort_pk>/students/<uuid:student_pk>/activate/` | `academic:cohort-student-activate` | reactivate the linked account |

These routes are mounted wherever `apps.academic.urls` is included in the root URL configuration.

## Services

| Service | Methods |
|---|---|
| `CohortService` | `get_cohorts`, `get_cohort`, `create_cohort`, `update_cohort`, `delete_cohort` |
| `StudentImportService` | `get_students`, `parse_csv`, `preview_import`, `import_students`, `create_student`, `activate_student`, `deactivate_student`, `delete_student`, `get_user_from_cohort`, `get_deletion_date` |

- `CohortService.get_cohorts` returns only cohorts belonging to the supplied university.
- `CohortService.get_cohort` retrieves a cohort only when it belongs to the supplied university.
- `create_cohort`, `update_cohort` and `delete_cohort` are atomic operations.
- `preview_import` does not write student entries to the database. It returns `valid_students`, `errors`, `duplicates` and `already_exists`.
- `import_students` creates the `CohortStudent` entries and links matching student accounts. It sends invitations only when `request` is provided.
- `activate_student` and `deactivate_student` operate on the account linked to a student entry in the specified cohort.
- `delete_student` removes the cohort entry and applies the cohort-removal account policy when appropriate.
- `get_deletion_date` returns a date six calendar months after the current date.

## Design choices

- **University-scoped queries**: service methods receive the university explicitly, so a university cannot retrieve or modify another university's cohorts through these operations.
- **UUID identifiers**: both cohort and cohort-student records use UUID primary keys.
- **Preview before import**: the application lets the user review valid rows and data-quality issues before committing the import.
- **Session-backed preview**: temporary cohort/import data is stored in the session between preview and confirmation; it is not persisted as a cohort until confirmation.
- **Atomic database operations**: cohort creation/update and student imports use database transactions to avoid partially applied operations.
- **Deferred invitations**: invitation emails are registered with `transaction.on_commit`, preventing emails from being sent for a transaction that rolls back.
- **Account lifecycle**: administrative deactivation and cohort removal use different deactivation reasons and have different consequences.

## Translations

User-facing texts of the application use Django's translation system:

| Texts | Where they are written |
|---|---|
| model labels and validation messages | [models/](../../apps/academic/models) |
| form labels and widgets | [forms/](../../apps/academic/forms) |
| success and error messages | [services/](../../apps/academic/services) and [views/](../../apps/academic/views) |
| page texts | [templates/academic/](../../apps/academic/templates/academic) |

Translations are stored in the shared `language/` folder at the project root. See [Internationalisation](../doc.md#internationalisation) in the main documentation to add or update a translation.

## Required configuration

- `apps.academic` must be included in `INSTALLED_APPS`.
- The root URL configuration must include `apps.academic.urls`.
- The project must use the custom user model from `accounts` and have the `University` profile available.
- The email backend must be configured for invitation delivery. In development, the console backend prints emails in the `web` container logs.
- The application relies on the shared translation configuration described in [Internationalisation](../doc.md#internationalisation).

## CSV format

The import service accepts CSV files up to 5 MB, with a `.csv` extension and UTF-8 encoding (a UTF-8 BOM is also accepted).

The first row must contain these column names:

| Column | Required | Meaning |
|---|---|---|
| `first_name` | yes | student's first name |
| `last_name` | yes | student's last name |
| `email` | yes | student's email address |

Both comma and semicolon separators are supported. The service chooses the separator by comparing their occurrences in the first 2,048 characters of the file.

Example:

```csv
first_name,last_name,email
Alice,Martin,alice@example.com
Bob,Durand,bob@example.com
```

Rows with missing required values or an invalid email are returned as errors in the preview. Repeated email addresses in the uploaded/manual input are returned as duplicates. Addresses already attached to the selected cohort are returned separately as already existing students.

## Tests

Run the application tests with:

```bash
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.academic
```

The test package is located in [apps/academic/tests/](../../apps/academic/tests). It contains:

| File | Scope |
|---|---|
| `test_cohort.py` | cohort and cohort-student models, forms, services and views |
| `test_student_import.py` | CSV parsing, import preview, student import and account lifecycle operations |

[← Back to the main documentation](../doc.md)
