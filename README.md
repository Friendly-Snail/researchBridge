# Research Bridge
***Rawindhya Hettiarachchi***

Research Bridge is a role-based web application that connects students with faculty research opportunities. Students can build profiles, discover positions that match their interests and technical experience, and submit applications. Professors can publish positions and review applicants, while department heads can approve professor accounts before those accounts gain access.

> **Project status:** Research Bridge is an academic/demo application.

## Table of contents

- [Research Bridge](#research-bridge)
  - [Table of contents](#table-of-contents)
  - [Features](#features)
    - [Students](#students)
    - [Professors](#professors)
    - [Department heads](#department-heads)
    - [Application foundations](#application-foundations)
  - [How the website works](#how-the-website-works)
  - [Technology stack](#technology-stack)
  - [Getting started](#getting-started)
    - [Prerequisites](#prerequisites)
    - [1. Clone the repository](#1-clone-the-repository)
    - [2. Create a fresh virtual environment](#2-create-a-fresh-virtual-environment)
    - [3. Start the application](#3-start-the-application)
    - [4. Stop the application](#4-stop-the-application)
  - [Database and seed data](#database-and-seed-data)
  - [Testing](#testing)
  - [Known limitations](#known-limitations)
  - [Production checklist](#production-checklist)

## Features

### Students

- Register and sign in with a student account.
- Maintain a profile containing contact information, major, GPA, graduation date, biography, programming languages, and research fields.
- Browse available research positions.
- Filter positions by required languages and research fields.
- View position details, including the professor, weekly hours, description, and requirements.
- Submit a cover letter and recommending-professor contact information.
- Avoid duplicate applications to the same position.
- Review submitted applications and their current status.

### Professors

- Register for a professor account associated with a department.
- Sign in after a department head verifies the account.
- Maintain a professional profile.
- Create research positions with descriptions, weekly-hour expectations, languages, and fields.
- Edit positions they own.
- Review student profiles and application materials.
- Move applications between `Pending`, `Interview`, `Accepted`, and `Rejected` states.

### Department heads

- Review pending professor registrations for their department.
- Verify a professor account or remove an unverified registration.

### Application foundations

- Password hashing through Werkzeug.
- Session-based authentication through Flask-Login.
- Form handling and validation through Flask-WTF and WTForms.
- SQLAlchemy models and relationships backed by SQLite by default.
- Reusable Jinja templates, Bootstrap components, custom responsive styling, and accessible navigation patterns.
- Custom 404 and 500 error pages.
- Automated model, form, route, authentication, and authorization tests with `pytest`.

## How the website works

1. A visitor registers as either a student or professor.
2. Student accounts can sign in immediately. A newly registered professor must first be approved by the appropriate department head.
3. A verified professor creates a research position and identifies its subject areas, technical requirements, expected weekly hours, and description.
4. A student browses or filters the position catalog, opens a position, and submits an application.
5. The professor reviews the student's profile, cover letter, and recommendation contact, then updates the application's status.
6. The student can return to the application to see its latest status and decision date.

The database uses joined-table inheritance for `Student` and `Professor`, both of which extend the base `User` model. Many-to-many relationships connect students and positions to `Language` and `Field` records. An `Application` connects one student to one position.

## Technology stack

| Layer | Technology |
| --- | --- |
| Web framework | Flask 3 |
| Templates and UI | Jinja2, Flask-Bootstrap, Bootstrap 3, custom CSS |
| Authentication | Flask-Login |
| Forms and validation | Flask-WTF, WTForms, WTForms-SQLAlchemy |
| Database and ORM | Flask-SQLAlchemy, SQLite by default |
| Date formatting | Flask-Moment |
| Password hashing | Werkzeug |
| Testing | pytest |
| Environment loading | python-dotenv |

Exact package versions are pinned in `requirements.txt`.

## Getting started

### Prerequisites

- Windows
- Python 3.10 or newer is recommended.
- `pip` must be available for that Python installation.
- Git is optional but recommended for cloning and contributing.

### 1. Clone the repository

```bash
git clone https://github.com/Friendly-Snail/researchBridge.git
cd <repository-directory>
```

Run all remaining commands from the directory containing `researchBridge.py` and `requirements.txt`.

### 2. Create a fresh virtual environment

Do not reuse a virtual environment copied from another computer. Virtual environments contain machine-specific interpreter paths and should be recreated after cloning.

Create a Windows virtual environment named `venv`, activate it, and install the project dependencies:

```console
py -m venv venv
./venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `python` still points to the wrong installation after activation, close the terminal, open a new one in the project directory, reactivate `venv`, and confirm the interpreter with:

```bash
python --version
python -m pip --version
```

### 3. Start the application

```console
python ./researchBridge.py
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000) in a browser. The first request creates the database tables and inserts the development reference data.

### 4. Stop the application

When you are finished, return to the terminal running Research Bridge and press `Ctrl+C` to stop the Flask development server.

Then deactivate the virtual environment:

```console
deactivate
```

The `python ./researchBridge.py` command starts Flask's development server. It is not suitable for production hosting.

## Database and seed data

On the first request, `researchBridge.py` calls `db.create_all()` and seeds the database when the relevant tables are empty. The starter data includes:

- Programming languages such as Python, Java, Rust, C, C++, and Assembly.
- Research fields such as machine learning, distributed computing, biology, physics, and robotics.
- Three initial departments.
- Development department-head accounts used to approve professor registrations.

The current seed routine contains predictable department-head credentials in source code. These accounts are for local demonstration only. Remove the hard-coded credentials and replace the seed process before any public deployment.

To intentionally reset local development data, first stop the server and back up any information you want to keep. Then remove the local `researchbridge.db` file and restart the application. The next request will recreate and reseed the database.

This project currently creates tables directly and does not include a database migration system. Schema changes should be paired with migrations before the application stores important or shared data.

## Testing

The test suite uses an isolated in-memory SQLite database, so tests do not modify the development database.

Run all tests from the project root:

```bash
python -m pytest -q
```

The documented baseline for the supplied code is:

```text
74 passed, 12 xfailed
```

The strict `xfail` cases describe known defects rather than silently skipping them. When a defect is fixed, remove the matching `@pytest.mark.xfail(strict=True)` marker; strict mode will flag an unexpected pass until the marker is removed.

For an optional branch-aware coverage report:

```bash
python -m pip install coverage
python -m coverage run --branch --source=app -m pytest -q
python -m coverage report -m
```

See `tests/README.md` for the suite organization, current coverage notes, and expected-failure details.

## Known limitations

The included tests currently document these gaps:

1. Four language/field membership helpers calculate a Boolean value but do not return it, so their add helpers are not reliably idempotent.
2. Position weekly hours and student GPA do not yet have complete range validation.
3. The invalid-old-password branch redirects to a nonexistent endpoint.
4. The professor dashboard currently queries all positions instead of only positions owned by the signed-in professor.
5. Several routes do not return a controlled 404 response when a position or application does not exist.
6. Some application routes require stronger role and ownership checks, including who may apply, view an application, or update its status.
7. A department head's verification action does not yet enforce that the target professor belongs to the same department.

Administrative POST actions should also receive consistent CSRF enforcement before the application is deployed outside a trusted development environment.

## Production checklist

Before deploying Research Bridge publicly:

- Resolve the expected test failures and make the complete test suite pass.
- Remove predictable seed credentials and provide a secure administrator bootstrap process.
- Disable Flask debug mode.
- Add a production WSGI server instead of using Flask's built-in development server.
- Enforce role, resource-ownership, and department-boundary checks on the server for every protected action.
- Apply CSRF protection consistently to every state-changing request.
- Add database migrations, persistent storage, backups, and a recovery plan.
- Configure HTTPS, secure session cookies, logging, error monitoring, and dependency updates.
- Review what profile and application data is exposed to each role.
- Run the test suite in continuous integration for every pull request.
