# Mosifra

**Mosifra** is a web application developed as part of a BUT Informatique project (SAÉ).  
The project was developed by: **Faivre-Andre Gabriel**, **Flaquire Célian**, **Bougrini Hatim**, **Bouyssou Martial**.

The application aims to facilitate the management of international internships by connecting students, universities and organizations.

For full technical and functional documentation, please refer to **[`/docs/doc.md`](docs/doc.md)**.

---

## 1. Prerequisites

Before installing the project, make sure you have the following tools installed:

- [Git](https://git-scm.com/)
- [Docker](https://www.docker.com/)
- Docker Compose

---

## 2. Installation

### Clone the repository
#### HTTPS
```bash
git clone https://github.com/S3-01/Mosifra.git
cd Mosifra
```

#### SSH
```bash
git clone git@github.com:S3-01/Mosifra.git
cd Mosifra
```

### Configure environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

If the `.env.example` file is not available, ask the development team for the required environment variables.

### Build and start the application

```bash
docker compose --env-file .env -f docker/compose.yaml up --build -d
```

Check that the containers are running:

```bash
docker compose --env-file .env -f docker/compose.yaml ps
```

### Apply database migrations

```bash
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py migrate
```

### Create an administrator (CITEF) account

```bash
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py createsuperuser
```

The application should now be accessible at:

**http://localhost:8000/**

---

## 3. Manual testing — User workflows

The following sections describe how to test the main user workflows.

### 3.1. CITEF account

The CITEF account is used to manage university invitations.

1. Log in using the CITEF account.
2. Open the university invitation management section.
3. Create an invitation for a university.
4. Retrieve the invitation email from the application logs if emails are configured to be displayed in the console.
5. Open the invitation link to activate the university account.
6. Complete the account activation process.

To monitor application logs:

```bash
docker compose --env-file .env -f docker/compose.yaml logs -f web
```

**Note:** The initial CITEF account must already exist or be configured by the development team.

### 3.2. University account

Once the university account has been activated:

1. Log in using the university account.
2. Access the cohort management section.
3. Create a cohort.
4. Add students to the cohort.
5. If available, use the CSV import feature to add several students at once.

Student invitations are sent after the students have been added.

### 3.3. Student account

Students receive an invitation to create their account.

The registration process follows these steps:

1. Open the invitation link received by email.
2. Fill in the registration form with the required personal information.
3. Confirm the email address by entering the verification code (MFA) sent by email.
4. Once the email address has been verified, access the password creation page.
5. Enter a password and confirm it.
6. Complete the registration process and access the application.

### 3.4. Testing with multiple accounts

For testing purposes, you can use several accounts with different roles.

Use fictional email addresses, for example:

| Role | Example email address |
|---|---|
| CITEF | citef@test.fr |
| University | universite1@test.fr |
| Student 1 | etudiant1@test.fr |
| Student 2 | etudiant2@test.fr |

Make sure that the accounts are created through the appropriate invitation and registration workflows.

---

## 4. Running tests

To run the entire test suite:

```bash
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test
```

To run tests for a specific application:

```bash
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.  academic.tests
```

```bash
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.accounts.tests
```

---

## 5. Useful Docker commands

### View running containers

```bash
docker compose --env-file .env -f docker/compose.yaml ps
```

### View application logs

```bash
docker compose --env-file .env -f docker/compose.yaml logs -f web
```

### Stop the application

```bash
docker compose --env-file .env -f docker/compose.yaml down
```

### Restart the application

```bash
docker compose --env-file .env -f docker/compose.yaml restart
```

### Open a shell inside the application container

```bash
docker compose --env-file .env -f docker/compose.yaml exec web bash
```

---

## 6. Documentation

For more detailed information about the project, its architecture, its applications and its features, please refer to:

**[`/docs/doc.md`](docs/doc.md)**

This document contains the project's complete technical documentation.