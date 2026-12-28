# EduLink — E-Learning & Private Tutoring Platform

EduLink is a Django web application that connects students with approved tutors through recorded courses and private tutoring sessions. It combines course enrollment, lesson progress tracking, session booking, reviews, role-based dashboards, and a REST API.

**Project status:** Local implementation, bonus features and regression testing completed. Public deployment and GitHub publication pending.

## Features

| Role | Capabilities |
| --- | --- |
| Visitor | Browse published courses and approved tutors; register and log in. |
| Student | Enroll in courses, access lessons, track progress, save session-based favorites, book or cancel tutoring sessions, review completed sessions, and view dashboard statistics. |
| Tutor | Manage own courses and lessons, publish courses, manage availability, confirm or cancel bookings, complete eligible sessions, and view dashboard statistics and ratings. Tutor approval is required for management features. |
| Administrator | Manage users and categories, approve tutors, and monitor courses, enrollments, availability, bookings, reviews, notifications, and chat through Django admin. |

**Bonus features included:** student–tutor chat scoped to each booking, DRF token
authentication, Chart.js analytics on the tutor dashboard, and in-site
notifications for booking status changes, reviews and messages.

## Technology Stack

- Python 3.14.8 (local development environment)
- Django 5.2.20 and Django REST Framework 3.18.3
- MySQL for local development; SQLite supported for deployment
- Django ORM, templates, HTML, CSS, Bootstrap 5 and Bootstrap Icons
- Pillow, python-dotenv and mysqlclient
- Git for version control

Exact Python package versions are listed in `requirements.txt`.

## Project Structure

```text
EduLink/
├── accounts/          # Authentication, profiles, roles and dashboards
├── courses/           # Catalog, lessons, enrollment and favorites
├── tutoring/          # Availability, bookings and reviews
├── api/               # REST serializers, permissions and endpoints
├── notifications/     # In-site notifications and navbar badge
├── chat/              # Student–tutor messaging
├── config/            # Django settings and root URLs
├── templates/         # Shared and application templates
├── static/            # CSS and logo
├── deployment/        # PythonAnywhere WSGI and setup guides
├── docs/
│   ├── erd/           # Database diagram and editable DBML
│   ├── screenshots/   # Interface and testing evidence
│   ├── API.md         # REST API documentation
│   └── EDULINK_DOCUMENTATION.md
├── .env.example
├── .gitignore
├── manage.py
└── requirements.txt
```

## Installation (Windows CMD)

Obtain the project source, open CMD in the project directory, and run:

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Generate a new secret key:

```cmd
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copy the generated value into `SECRET_KEY` in your private `.env` file. Do not commit this file.

### MySQL configuration (local development)

Start MySQL and execute the following SQL as an authorized database administrator. Replace the example password with your own strong password. If the user already exists, configure the existing account instead.

```sql
CREATE DATABASE edulink CHARACTER SET utf8mb4;
CREATE USER 'edulink_user'@'localhost' IDENTIFIED BY 'REPLACE_WITH_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON edulink.* TO 'edulink_user'@'localhost';
GRANT ALL PRIVILEGES ON test_edulink.* TO 'edulink_user'@'localhost';
```

Edit `.env`:

```dotenv
SECRET_KEY=REPLACE_WITH_GENERATED_SECRET
DEBUG=True
PRODUCTION=False
ALLOWED_HOSTS=localhost,127.0.0.1
DB_ENGINE=django.db.backends.mysql
DB_NAME=edulink
DB_USER=edulink_user
DB_PASSWORD=REPLACE_WITH_STRONG_PASSWORD
DB_HOST=127.0.0.1
DB_PORT=3306
SQLITE_NAME=db.sqlite3
```

### SQLite alternative

For a separate SQLite installation, change these values in `.env`:

```dotenv
DB_ENGINE=django.db.backends.sqlite3
SQLITE_NAME=db.sqlite3
```

MySQL remains the primary local development database. SQLite uses a separate database file and does not automatically import MySQL data.

### Initialize and run

```cmd
python manage.py migrate
python manage.py seed_demo_data
python manage.py createsuperuser
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/ in a browser. The administration interface is at http://127.0.0.1:8000/admin/.

## Database & ERD

The project defines ten application models: Profile, Category, Course, Lesson, Enrollment, AvailabilitySlot, Booking, Review, Notification and ChatMessage. It also uses Django's User model and an automatically generated many-to-many table for completed lessons.

![EduLink Entity Relationship Diagram](docs/erd/edulink_erd.png)

[SVG diagram](docs/erd/edulink_erd.svg) · [Editable DBML](docs/erd/edulink.dbml)

The diagram shows all ten application models plus Django's auth user and the
generated completed-lessons join table, including the bonus Notification and
ChatMessage models. Enrollment progress is calculated, not stored as a separate
database field. The diagram can be regenerated with
`python docs/erd/generate_erd.py`.

## Demo Accounts

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `Abdullah` | `EduLink@2027` |
| Student | `student_demo` | `EduLink@2027` |
| Approved tutor | `tutor_demo` | `EduLink@2027` |

Run `python manage.py seed_demo_data` to create or update these accounts on any
database. The command is idempotent and also creates 5 categories, a published
Django course with 3 lessons, an enrollment with progress, future availability
slots, a pending booking, a completed booking and a 5-star review. Accept
`--password YOUR_PASSWORD` to use a different demo password.

## REST API

Base URL: `http://127.0.0.1:8000/api/`

| Method | Endpoint | Access |
| --- | --- | --- |
| GET | `/api/courses/` | Public |
| GET | `/api/courses/{id}/` | Public |
| GET | `/api/bookings/` | Authenticated student; own bookings only |
| POST | `/api/bookings/` | Authenticated student |
| POST | `/api/auth/token/` | Public; obtain DRF token with username and password |

Public course endpoints expose published courses from approved tutors. Course detail includes lesson summaries, not protected lesson content. Both session authentication and token authentication (`Authorization: Token <key>`) are supported.

### Public requests

```cmd
curl http://127.0.0.1:8000/api/courses/
curl http://127.0.0.1:8000/api/courses/1/
```

Replace `1` with an existing published course ID.

### Create a booking

Log in as a student at `/accounts/login/`, then open `/api/bookings/` in the same browser and use the DRF browsable API POST form. Session authentication requires a valid CSRF token for POST requests. Alternatively, obtain a token:

```cmd
curl -X POST http://127.0.0.1:8000/api/auth/token/ -d "username=student_demo&password=EduLink@2027"
curl http://127.0.0.1:8000/api/bookings/ -H "Authorization: Token YOUR_TOKEN"
```

Example JSON body (replace the slot ID with an available future slot):

```json
{
  "slot_id": 1,
  "note": "I would like help with Django models."
}
```

Successful creation returns HTTP 201 and a pending booking. GET returns HTTP 200; invalid input or unavailable slots return 400; unauthorized access returns 403; missing resources return 404; unsupported methods return 405.

## Business Rules

1. Only approved tutors are publicly listed and eligible for bookings.
2. A student cannot enroll in the same course twice.
3. Progress is calculated as completed course lessons divided by total lessons, multiplied by 100 (zero for courses without lessons).
4. New availability must be in the future, with end time after start time.
5. Availability slots for the same tutor must not overlap.
6. A slot cannot have multiple non-cancelled bookings; cancelled slots may be booked again if still in the future.
7. Booking transitions are validated: pending to confirmed or cancelled; confirmed to done or cancelled, subject to actor and time restrictions. Completion requires the session to have ended.
8. Only completed bookings can receive a review, with one review per booking and a rating from 1 to 5.
9. Role-based permissions restrict student, tutor and administrator operations.
10. Students and tutors may manage only their authorized records.

## Testing & Quality Assurance

Run the automated suite:

```cmd
python manage.py test -v 1
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pip check
```

Recorded final local regression results (28 December 2026):

| Database | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| MySQL | 772 | 0 | 25.997 s |
| SQLite | 772 | 0 | 29.092 s |

The suite covers authentication, role permissions, course management, enrollment, lesson progress, favorites, availability, booking transitions, reviews, API behavior, token authentication, notifications, chat, demo seeding, concurrency and query performance. The developer also reported 116 successful manual UI and responsive checks. Responsive checks used browser device simulation.

Measured query counts in the corresponding automated performance tests remained constant as fixture sizes increased:

| Operation | Queries before and after scaling |
| --- | --- |
| API course list | 1 → 1 |
| API course detail | 2 → 2 |
| API booking list | 1 → 1 |
| Tutor availability page | 5 → 5 |

These are test-specific measurements, not universal production request totals.

## Security

- Django authentication, password hashing, CSRF protection and role-based access checks.
- Ownership validation and server-side form and API validation.
- Database transactions and concurrency protection for sensitive operations.
- SQLite uses immediate transactions; MySQL supports row-level locking.
- Environment-based secrets and separate development/production settings.
- Production mode disables DEBUG and enables HTTPS redirection, secure session and CSRF cookies, HSTS and frame protection.

The local deployment check reported two remaining warnings for HSTS subdomains and preload (W005 and W021). These options are intentionally disabled pending domain and HTTPS verification. Actual hosting configuration must still be tested.

## Screenshots

Interface and testing screenshots are stored under `docs/screenshots/` (public,
student, tutor, API and admin views).

## Deployment

Target hosting: PythonAnywhere, using SQLite. Ready-to-use deployment files are in
`deployment/`:

- `deployment/README.md` — step-by-step PythonAnywhere setup.
- `deployment/pythonanywhere_wsgi.py` — WSGI configuration template.
- `deployment/.env.production.example` — private environment template.

- Live website: pending deployment.
- GitHub repository: pending publication.

Deployment requires a private environment configuration, `DEBUG=False`, `PRODUCTION=True`, the correct allowed host, database migrations, static file collection, WSGI configuration and static/media mappings. Verify HTTPS behavior and demo accounts on the hosted site before submission.

## Author

**Abdullah Hael Al-Kurd**  
Web Computing — Islamic University of Gaza  
Academic project, 2026–2027.
