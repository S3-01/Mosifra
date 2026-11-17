# Mosifra documentation

Main entry point of the project documentation. It gives the global picture and links to the documentation of each application.

## Contents

- [Overview](#overview)
- [Applications](#applications)
- [Project layout](#project-layout)
- [Running the project](#running-the-project)
- [Configuration](#configuration)
- [Conventions](#conventions)
- [Documentation layout](#documentation-layout)

## Overview

Mosifra is a Django project with four kinds of users: students, universities, professionals and CITEF. Accounts are created through invitation links, and every user type is described by a role and, when needed, a profile.

The stack is Django with PostgreSQL, run through Docker Compose.

## Applications

| Application | Description | Documentation |
|---|---|---|
| `accounts` | User model, role profiles and invitation-based registration with email confirmation | [docs/accounts/doc.md](accounts/doc.md) |
| `institutions` | Institution creation by CITEF with its manager account, manager activation and institution record | [docs/institutions/doc.md](institutions/doc.md) |

## Project layout

```
.
├── apps/           Django applications, one folder per application
│   ├── accounts/
│   └── institutions/
├── config/         project settings and root URL configuration
├── docker/         Docker Compose configuration (compose.yaml)
├── docs/           documentation (this folder)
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
| Follow the server logs | `docker compose --env-file .env -f docker/compose.yaml logs -f web` |
| Stop and erase the database | `docker compose --env-file .env -f docker/compose.yaml down -v` |

The development server listens on `http://localhost:8000`.

## Configuration

The configuration is read from the `.env` file at the root of the repository (database credentials, secret key, debug flag, email backend). The containers are described in [docker/compose.yaml](../docker/compose.yaml).

In development, the console email backend prints every email, with its links, in the logs of the `web` container.

## Conventions

- **Layers**: forms validate the user input, views check the context of the request, services hold the business logic and write to the database.
- **Docstrings**: reStructuredText, PyCharm style (`:param`, `:type`, `:return:`, `:rtype:`, `:raises`).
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
