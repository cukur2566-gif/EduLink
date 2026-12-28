# EduLink REST API Documentation

## Overview

Base URL (local): `http://127.0.0.1:8000/api/`

The API uses Django REST Framework with session authentication and token
authentication (`Authorization: Token <key>`). Public course endpoints require no login. Booking operations require an authenticated student with a student profile who is not a superuser. The production URL will be added after deployment.

## Endpoints

| Method | Path | Access | Success |
|---|---|---|---|
| GET | `/api/courses/` | Public | 200 |
| GET | `/api/courses/{id}/` | Public | 200 |
| GET | `/api/bookings/` | Student | 200 |
| POST | `/api/bookings/` | Student | 201 |
| POST | `/api/auth/token/` | Public | 200 |

All examples below are illustrative, not captured live responses. IDs, dates, image URLs and timestamps depend on the database.

## 1. List courses

`GET /api/courses/`

```cmd
curl http://127.0.0.1:8000/api/courses/
```

Example response (200 OK):

```json
[
  {
    "id": 1,
    "title": "Django Web Development Masterclass",
    "description": "Learn Django and REST APIs.",
    "category": {"id": 1, "name": "Web Development"},
    "tutor_id": 3,
    "tutor_name": "Mohammed Hassan",
    "level": "intermediate",
    "price": "75.00",
    "image": null,
    "lesson_count": 3,
    "created_at": "2026-12-20T10:00:00+02:00"
  }
]
```

Only published courses belonging to approved tutors are returned, ordered by creation date and ID descending. An empty result is an empty array. All response fields are read-only. Price is a decimal string under standard DRF settings; image is a URL or null. No API pagination or search parameters are implemented in the supplied views.

## 2. Retrieve course details

`GET /api/courses/{id}/`

```cmd
curl http://127.0.0.1:8000/api/courses/1/
```

Example response (200 OK):

```json
{
  "id": 1,
  "title": "Django Web Development Masterclass",
  "description": "Learn Django and REST APIs.",
  "category": {"id": 1, "name": "Web Development"},
  "tutor_id": 3,
  "tutor_name": "Mohammed Hassan",
  "level": "intermediate",
  "price": "75.00",
  "image": null,
  "lesson_count": 3,
  "created_at": "2026-12-20T10:00:00+02:00",
  "lessons": [
    {"id": 1, "title": "Introduction to Django", "order": 1},
    {"id": 2, "title": "Django Models, ORM and MySQL", "order": 2},
    {"id": 3, "title": "Django Views and Templates", "order": 3}
  ],
  "updated_at": "2026-12-21T10:00:00+02:00"
}
```

Lesson content and video URLs are not exposed. Missing, unpublished or ineligible courses return 404. Tutor names use the full name when available, otherwise the username.

## 3. List student bookings

`GET /api/bookings/`

Log in at `/accounts/login/` as a student and open the endpoint in the same browser. The session cookie authenticates the request. Only the current student's bookings are returned, ordered by creation date and ID descending.

Example response (200 OK):

```json
[
  {
    "id": 7,
    "slot": {
      "id": 7,
      "tutor_id": 3,
      "tutor_name": "Mohammed Hassan",
      "date": "2027-01-04",
      "start_time": "11:00:00",
      "end_time": "12:00:00"
    },
    "status": "pending",
    "status_display": "Pending",
    "note": "Help with Django models.",
    "created_at": "2026-12-28T10:00:00+02:00",
    "updated_at": "2026-12-28T10:00:00+02:00"
  }
]
```

Booking statuses: `pending`, `confirmed`, `cancelled`, `done`. All list response fields are read-only. An empty booking list returns `[]`.

## 4. Create a booking

`POST /api/bookings/`

Content-Type: `application/json`

| Field | Type | Required | Validation |
|---|---|---|---|
| slot_id | Integer | Yes | At least 1; existing eligible future slot |
| note | String | No | Blank allowed; trimmed; maximum 1000 characters; defaults to empty string |

```json
{
  "slot_id": 8,
  "note": "I would like help with Django models."
}
```

Replace the example ID with a currently available future slot. The authenticated student is assigned by the server; clients cannot set the student or booking status. BookingService enforces tutor approval, slot availability and booking rules. Successful creation returns 201 Created and a booking object with the same fields as a single item in the GET example, initially with status `pending`.

### Browser testing and CSRF

1. Start the local server with `python manage.py runserver`.
2. Log in at `http://127.0.0.1:8000/accounts/login/` as a student.
3. Open `http://127.0.0.1:8000/api/bookings/` in the same browser.
4. Use the DRF browsable API POST form with an available slot ID and optional note.
5. Verify HTTP 201 and refresh the GET list.

For a programmatic POST using session authentication, send the authenticated session cookie, CSRF cookie and matching `X-CSRFToken` header. Do not share real session cookies or tokens. Example Windows CMD template (replace all placeholders with values from your own authenticated local session):

```cmd
curl -X POST http://127.0.0.1:8000/api/bookings/ -H "Content-Type: application/json" -H "X-CSRFToken: YOUR_CSRF_TOKEN" -b "sessionid=YOUR_SESSION_ID; csrftoken=YOUR_CSRF_COOKIE" -d "{\"slot_id\":8,\"note\":\"Django help\"}"
```

## 5. Obtain an API token (bonus)

`POST /api/auth/token/`

Content-Type: `application/x-www-form-urlencoded` or `application/json`

```json
{"username": "student_demo", "password": "EduLink@2027"}
```

Successful response (200 OK):

```json
{"token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"}
```

Invalid credentials return `400 Bad Request`. Send the returned token in the
`Authorization` header for authenticated requests:

```cmd
curl http://127.0.0.1:8000/api/bookings/ -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

## HTTP status codes and errors

| Code | Meaning |
|---|---|
| 200 | Successful retrieval |
| 201 | Booking created |
| 400 | Invalid input or business-rule violation |
| 403 | Access denied or CSRF failure |
| 404 | Course or slot not found |
| 405 | Unsupported HTTP method |

Illustrative validation error for a missing slot ID (400):

```json
{"slot_id": ["This field is required."]}
```

Illustrative role permission error (403):

```json
{"detail": "Only students can access this endpoint."}
```

Illustrative already-booked slot error (400):

```json
["This slot is already booked."]
```

Business-rule errors may be arrays or field-keyed objects because Django validation errors are converted to DRF validation errors. Exact messages can depend on the failure and framework configuration. Booking updates, cancellations, completion and reviews are handled by the web application, not by these API endpoints. HEAD and OPTIONS may also be provided by DRF automatically.

## Implementation and security

- `api/serializers.py`: seven serializers for courses, categories, lesson summaries, slots and bookings.
- `api/views.py`: three generic views; public course filtering and student-specific booking filtering.
- `api/permissions.py`: `IsStudent` custom permission.
- `api/urls.py`: three named URL patterns mounted under `/api/`.
- Course queries use `select_related`, `Count` and lesson prefetching for detail.
- Booking queries select related slots and tutors.
- Booking creation delegates to the shared transactional BookingService.
- Public serializers exclude private contact information and protected lesson content.

## Automated verification

```cmd
python manage.py test api -v 1
```

The API suite contains 108 tests covering courses, bookings, token authentication, security and query performance. Final local project regression passed 772 tests on MySQL and 772 on SQLite. Recorded API query scaling: course list 1 to 1, course detail 2 to 2, booking list 1 to 1. These are test-specific measurements, not production request totals.

Public deployment and live HTTPS verification remain pending.
