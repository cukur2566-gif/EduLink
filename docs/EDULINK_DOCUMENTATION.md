# EduLink — Project Documentation

**Advanced Web Programming · Django**  
Faculty of Information Technology — The Islamic University  
Academic Year 2026–2027

| Field | Value |
| --- | --- |
| Student name | Abdullah Elkurd |
| University ID | 120231200 |
| Website link | Pending PythonAnywhere deployment (`https://<username>.pythonanywhere.com`) |
| GitHub code link | Pending publication (`https://github.com/<username>/EduLink`) |
| Submission deadline | January 5, 2027 |

## 1. Project Idea

EduLink is an integrated electronic educational platform that brings together two
learning modes in one Django web application backed by a relational database:

1. **Self-paced recorded courses** — students browse published courses with search,
   category filtering and pagination, enroll once, study lessons in order, mark
   completed lessons and follow a programmatically calculated progress bar
   `(completed lessons ÷ total lessons) × 100`.
2. **Live private tutoring sessions** — students browse approved tutors and their
   reviews, book a published future availability slot, follow the booking lifecycle
   (`pending → confirmed → done`, with `cancelled` allowed under defined conditions),
   chat with the tutor about the booking, and leave one review after completion.

The two modes are integrated: a student who struggles with a course lesson can book
a private session with the tutor for an explanation, while tutors expand their
reach by publishing courses and converting course students into live sessions.

## 2. Roles and Permissions

| Role | Capabilities |
| --- | --- |
| Visitor | Browse published courses and approved tutors; register and log in. Redirected to login when attempting student or tutor actions. |
| Student | Enroll in courses, view lessons and progress, save favorites in the session, browse approved tutors, book/cancel sessions, chat, receive notifications, and review completed bookings. |
| Tutor | Created unapproved; after admin approval: manage own courses and lessons, publish courses, manage own availability, confirm/reject/complete bookings, chat, receive notifications, and view dashboard statistics and charts. |
| Administrator | Approve tutors via a custom admin action, manage categories, and review all courses, enrollments, slots, bookings, reviews, notifications and chat messages from the customized Django admin panel. |

Role separation is enforced in code with `login_required` and the custom
`role_required` / `student_required` / `tutor_required` / `approved_tutor_required`
decorators, plus ownership checks and permission classes in the REST API. No role
can access another role's pages or records.

## 3. Database Design

The project is divided into separate Django apps: `accounts`, `courses`, `tutoring`,
`api`, `notifications` and `chat`. It defines ten application models with
One-to-One, One-to-Many and Many-to-Many relationships:

| App | Model | Core fields & relationship |
| --- | --- | --- |
| accounts | `Profile` | One-to-One with `User`; `role`, `is_approved`, `specialization`, `hourly_rate`, `last_activity` |
| courses | `Category` | `name`, `description`; One-to-Many with `Course` |
| courses | `Course` | FK to tutor (`User`) and `Category`; `title`, `description`, `level`, `price`, `is_published` |
| courses | `Lesson` | FK to `Course`; `title`, `content`, `order` (unique per course) |
| courses | `Enrollment` | FK to student (`User`) and `Course` (unique pair); M2M `completed_lessons` with `Lesson` |
| tutoring | `AvailabilitySlot` | FK to tutor; `date`, `start_time`, `end_time`; future and non-overlapping |
| tutoring | `Booking` | FK to student and `AvailabilitySlot`; `status` (`pending`, `confirmed`, `cancelled`, `done`), `note` |
| tutoring | `Review` | One-to-One with `Booking`; `rating` (1–5), `comment` |
| notifications | `Notification` | FK to `User` and optional `Booking`; `kind`, `message`, `is_read` |
| chat | `ChatMessage` | FK to `Booking` and `User`; `body`, `is_read` |

The ERD diagram is available in `docs/erd/edulink_erd.png` (and SVG/DBML).
The local development database is **MySQL**; PythonAnywhere deployment uses
**SQLite** as required by the hosting environment.

## 4. Business Rules (BR-1 to BR-10)

Every rule is enforced in models, forms, services or views — not merely by hiding
buttons in templates:

- **BR-1** — Unapproved tutors are excluded from the public directory, course
  visibility and booking creation.
- **BR-2** — A unique constraint on `(student, course)` plus enrollment service
  checks prevent duplicate enrollments.
- **BR-3** — Progress is calculated as completed course lessons divided by total
  lessons × 100 (0% for courses without lessons).
- **BR-4** — Availability must be in the future with `end_time > start_time`
  (form validation, `clean()` and DB check constraint).
- **BR-5** — Overlapping slots for the same tutor are rejected with transactional
  locking.
- **BR-6** — A non-cancelled booking occupies its slot once; cancelling releases
  the slot if it has not started. Started or ended slots cannot be booked.
- **BR-7** — Only `pending → confirmed`, `pending/cancelled`, `confirmed → done`,
  `confirmed → cancelled` are permitted, with actor and time restrictions; all
  other transitions are rejected with clear error messages.
- **BR-8** — A review requires a `done` booking, one review per booking, rating 1–5.
- **BR-9** — Only students enroll, book and review; only approved tutors create
  courses, lessons and slots.
- **BR-10** — Ownership checks ensure tutors manage only their own courses/slots
  and students see only their own bookings, reviews, notifications and chats.

## 5. Technical Implementation

- **Templates** inherited from `base.html` with role-aware navbar, footer and
  `{% block content %}`, built-in filters (`|date`, `|length`, `|truncatewords`,
  `|floatformat`), and custom filters in `courses/templatetags/course_filters.py`
  (`course_price`, `progress_percent`, `level_badge`).
- **Static files** organized in `static/css/style.css` and `static/images/logo.svg`,
  with Bootstrap 5, Bootstrap Icons, responsive layouts and Chart.js on the tutor
  dashboard.
- **Function-based views** handling GET/POST, named URLs used with `{% url %}`,
  forms with validation and CSRF protection, and user feedback via `messages`.
- **Authentication** with registration, login/logout, `login_required`, custom
  `role_required` decorator, and `LastActivityMiddleware` recording `last_activity`.
- **Session usage** stores favorite course IDs (`courses/favorites.py`).
- **Custom admin** with `list_display`, `search_fields`, `list_filter` and the
  `Approve selected tutors` / `Unapprove selected tutors` actions.
- **REST API (DRF)** with serializers, permissions and session + token auth:
  `GET /api/courses/`, `GET /api/courses/{id}/`, `GET|POST /api/bookings/`,
  `POST /api/auth/token/`.
- **Bonus features** — student–tutor chat scoped to a booking, DRF token
  authentication, Chart.js analytics on the tutor dashboard, and in-site
  notifications for booking accept/reject/cancel/complete, reviews and messages.
- **Security** — secrets loaded from an ignored `.env` file, `DEBUG=False` and
  `PRODUCTION=True` in deployment (HTTPS redirect, secure cookies, HSTS,
  `X_FRAME_OPTIONS=DENY`), plus transactional locking for concurrency safety.

## 6. How to Run Locally

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Set `SECRET_KEY` and MySQL credentials in `.env`, then:

```cmd
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/admin/.

Run the automated test suite:

```cmd
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

## 7. Demo Accounts

Created by `python manage.py seed_demo_data` (password `EduLink@2027`):

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `Abdullah` | `EduLink@2027` |
| Approved tutor | `tutor_demo` | `EduLink@2027` |
| Student | `student_demo` | `EduLink@2027` |

The seed command also creates 5 categories, a published Django course with 3
lessons, an enrollment with progress, future availability slots, a pending
booking, a completed booking and a 5-star review.

## 8. API Examples

```cmd
curl https://<username>.pythonanywhere.com/api/courses/
curl https://<username>.pythonanywhere.com/api/courses/1/
```

Obtain an API token and use it for student booking endpoints:

```cmd
curl -X POST https://<username>.pythonanywhere.com/api/auth/token/ -d "username=student_demo&password=EduLink@2027"
curl https://<username>.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN"
curl -X POST https://<username>.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" -d "{\"slot_id\":1,\"note\":\"Help with Django models\"}"
```

Detailed API behavior and status codes are documented in `docs/API.md`.

## 9. Deployment

Target hosting: PythonAnywhere with SQLite. Step-by-step instructions are in
`deployment/README.md`, with a WSGI template in `deployment/pythonanywhere_wsgi.py`
and a private environment template in `deployment/.env.production.example`.
