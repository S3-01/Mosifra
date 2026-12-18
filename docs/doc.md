# Mosifra documentation

Main entry point of the project documentation. It gives the global picture and links to the documentation of each application.

## Contents

- [Overview](#overview)
- [Applications](#applications)
- [Project layout](#project-layout)
- [Running the project](#running-the-project)
- [Configuration](#configuration)
- [Internationalisation](#internationalisation)
- [Conventions](#conventions)
- [Documentation layout](#documentation-layout)

## Overview

Mosifra is a Django project with four kinds of users: students, universities, professionals and CITEF. Accounts are created through invitation links, and every user type is described by a role and, when needed, a profile.

The stack is Django with PostgreSQL, run through Docker Compose. The interface is available in English and French.

## Applications

| Application | Description | Documentation |
|---|---|---|
| `accounts` | User model, role profiles and invitation-based registration with email confirmation | [docs/accounts/doc.md](accounts/doc.md) |
| `institutions` | Institution creation by CITEF with its manager account, manager activation, institution record and authenticated institution list | [docs/institutions/doc.md](institutions/doc.md) |
| `academic` | University cohorts, student lists, CSV imports and student account lifecycle | [docs/academic/doc.md](academic/doc.md) |

## Project layout

```
.
├── apps/           Django applications, one folder per application
│   ├── accounts/
│   └── institutions/
├── config/         project settings and root URL configuration
├── docker/         Docker Compose configuration (compose.yaml)
├── docs/           documentation (this folder)
├── language/       translation files, shared by every application
└── manage.py
```

## Running the project

Every command runs through Docker Compose. The `web` service runs Django and the `db` service runs PostgreSQL.

| Task | Command |
|---|---|
| Build and start the containers | `docker compose --env-file .env -f docker/compose.yaml up -d --build` |
| Apply the migrations | `docker compose --env-file .env -f docker/compose.yaml exec web python manage.py migrate` |
| Generate the migrations of an app | `docker compose --env-file .env -f docker/compose.yaml exec web python manage.py makemigrations <app>` |
| Open a Django shell | `docker compose --env-file .env -f docker/compose.yaml exec web python manage.py shell` |
| Run the tests of an app | `docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.<app>` |
| Extract the texts to translate | `docker compose --env-file .env -f docker/compose.yaml exec web python manage.py makemessages -l <language> --ignore=docs` |
| Compile the translations | `docker compose --env-file .env -f docker/compose.yaml exec web python manage.py compilemessages --ignore=.venv` |
| Follow the server logs | `docker compose --env-file .env -f docker/compose.yaml logs -f web` |
| Stop and erase the database | `docker compose --env-file .env -f docker/compose.yaml down -v` |

The development server listens on `http://localhost:8000`.

## Configuration

The configuration is read from the `.env` file at the root of the repository (database credentials, secret key, debug flag, email backend). The containers are described in [docker/compose.yaml](../docker/compose.yaml).

In development, the console email backend prints every email, with its links, in the logs of the `web` container.

## Internationalisation

Every user-facing text (form labels, error messages, emails, pages) goes through the Django translation system. Source texts are written in English and the translations live in a single folder, `language/`, shared by every application. Adding a language never requires a change in the Python code.

### Writing translatable texts

| Where | How |
|---|---|
| Forms and class constants | `from django.utils.translation import gettext_lazy as _`, then `label=_('First name')`. The lazy version is required because these values are built at import time. |
| Code run for each request | `gettext` (or `gettext_lazy`) with the same `_()` notation. |
| Templates | `{% load i18n %}` right after `{% extends %}`, then `{% trans "Text" %}`. Use `{% blocktranslate %}` for a text with variables. |
| Text with a variable | named placeholder, `_('Follow this link: %(url)s') % {'url': url}`. An f-string cannot be extracted. |

### Layout

```
language/
└── fr/
    └── LC_MESSAGES/
        ├── django.po       texts and their translations, edited by hand
        └── django.mo       compiled file read by Django, generated
```

There is one folder per translated language. English is the source language and needs no file. The `<language>/LC_MESSAGES/django` path is required by `gettext`: any other layout is silently ignored.

### Configuration

| Setting | Value |
|---|---|
| `LOCALE_PATHS` | `[BASE_DIR / 'language']` |
| `LANGUAGES` | the supported languages: English and French |
| `MIDDLEWARE` | `django.middleware.locale.LocaleMiddleware`, after the session middleware and before `CommonMiddleware` |
| Root URL configuration (`config/urls.py`) | `path('i18n/', include('django.conf.urls.i18n'))`, which provides the `set_language` route used by the language selector |
| `LANGUAGE_COOKIE_AGE` | optional, how long the chosen language is remembered (until the browser is closed by default) |

The language of a request is chosen in this order: the cookie set by the language selector, the `Accept-Language` header of the browser, then `LANGUAGE_CODE` (English).

The `makemessages` and `compilemessages` commands need the GNU `gettext` tools, which the Docker image installs. The Compose service compiles the catalogs on startup before running migrations and starting Django, so edits to a `.po` file take effect without committing generated `.mo` files.

Always run them with `python manage.py`, never with `django-admin`: `django-admin` does not load the project settings, so it does not see `LOCALE_PATHS` and fails with `Unable to find a locale path`. `compilemessages` is given `--ignore=.venv` so that it skips the virtual environment stored in the project folder.

### Language selector

The [language_selector.html](../apps/accounts/templates/accounts/language_selector.html) template displays a drop-down list of the languages of `LANGUAGES` and a button. It is included in the shared navigation bar for authenticated users and separately on the public home page. Submitting it posts to the `set_language` view of Django, which stores the choice in the `django_language` cookie and redirects to the current page.

Include it in any page with:

```
{% include "accounts/language_selector.html" %}
```

A language added to `LANGUAGES` appears in the list without any change in the template. The names of the languages are shown in their own language, and the two labels of the selector, "Language" and "Change", are translated like any other text.

### Translating

1. Write the new text in English with `_()` or `{% trans %}`.
2. Run `python manage.py makemessages -l fr --ignore=docs`. Existing translations are kept and new texts are added to `django.po`.
3. Fill in the `msgstr` of each new `msgid` in `language/fr/LC_MESSAGES/django.po`.
4. Run `python manage.py compilemessages --ignore=.venv`.
5. Restart the server.

Each catalog must contain only one entry for an exact `msgid`. Reuse an existing `msgid` wherever the same text appears; create a new one only when the source text is genuinely different. When consolidating duplicate entries, merge their source references and keep the translation from the first (highest) entry in the catalog.

### Adding a language

1. Add the language to `LANGUAGES`.
2. Run `python manage.py makemessages -l <code> --ignore=docs`. A code with a region uses an underscore for the folder, for example `pt_BR`.
3. Translate the `django.po` file and run `python manage.py compilemessages --ignore=.venv`.

### Limits

- An email is sent in the language of the request that triggers it, which is the sender's language, not the recipient's.
- The chosen language is stored in a cookie, not on the user account: it is lost when the cookie is cleared and it is not used to pick the language of the emails.

## Conventions

- **Layers**: forms validate the user input, views check the context of the request, services hold the business logic and write to the database.
- **Docstrings**: reStructuredText, PyCharm style (`:param`, `:type`, `:return:`, `:rtype:`, `:raises`).
- **Texts**: no user-facing text is written without a translation function. Source texts are in English, wrapped in `gettext_lazy` (`_()`) in Python and in `{% trans %}` in templates. See [Internationalisation](#internationalisation).
- **Tests**: each application keeps its tests in `apps/<app>/tests/`.

## Documentation layout

```
docs/
├── doc.md              this file: global documentation and menu
└── <app>/
    └── doc.md          documentation of one application
```

Rules to keep the documentation consistent:

- This file is the menu: every application documentation is linked in the [Applications](#applications) table.
- Every application documentation starts and ends with a link back to this file.
- A new application documentation follows the section order of [the `accounts` documentation](accounts/doc.md).
