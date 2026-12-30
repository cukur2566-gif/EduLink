# توثيق EduLink API

الرابط الأساسي:

- على الموقع: `https://Abdullah21.pythonanywhere.com/api/`
- محلياً: `http://127.0.0.1:8000/api/`

## نقاط الوصول

| الطريقة | المسار | الوظيفة | الصلاحية |
| --- | --- | --- | --- |
| GET | `/api/courses/` | الدورات المنشورة | للجميع |
| GET | `/api/courses/{id}/` | تفاصيل دورة | للجميع |
| POST | `/api/auth/token/` | الحصول على token | اسم مستخدم وكلمة سر |
| GET | `/api/bookings/` | حجوزاتي | طالب |
| POST | `/api/bookings/` | حجز جديد | طالب |

الأمثلة مكتوبة لـ Windows CMD. الأرقام والتواريخ بتختلف حسب البيانات.

## تسجيل الدخول

الحجوزات بتحتاج token:

```cmd
curl -X POST https://Abdullah21.pythonanywhere.com/api/auth/token/ -d "username=student_demo&password=EduLink@2027"
```

```json
{"token": "YOUR_TOKEN"}
```

وبعدها ابعته مع كل طلب:

```
Authorization: Token YOUR_TOKEN
```

وإذا كنت مسجّل دخول بالمتصفح، بتقدر تفتح `/api/bookings/` مباشرة.

## الدورات

```cmd
curl https://Abdullah21.pythonanywhere.com/api/courses/
```

الرد `200`:

```json
[
  {
    "id": 1,
    "title": "Django Web Development Masterclass",
    "description": "Build complete web applications with Django, MySQL, templates and REST APIs.",
    "category": {"id": 1, "name": "Web Development"},
    "tutor_id": 2,
    "tutor_name": "Mohammed Hassan",
    "level": "intermediate",
    "price": "75.00",
    "image": null,
    "lesson_count": 3,
    "created_at": "2026-12-29T21:20:34+02:00"
  }
]
```

بتظهر بس الدورات المنشورة لمدرّسين معتمدين، الأحدث أولاً.

## تفاصيل دورة

```cmd
curl https://Abdullah21.pythonanywhere.com/api/courses/1/
```

نفس الحقول السابقة، ومعها `updated_at` وقائمة الدروس:

```json
"lessons": [
  {"id": 1, "title": "Introduction to Django and Project Structure", "order": 1},
  {"id": 2, "title": "Django Models, ORM and MySQL", "order": 2}
]
```

محتوى الدروس نفسه ما بيظهر.

## حجوزاتي

```cmd
curl https://Abdullah21.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN"
```

الرد `200`:

```json
[
  {
    "id": 1,
    "slot": {
      "id": 1,
      "tutor_id": 2,
      "tutor_name": "Mohammed Hassan",
      "date": "2026-12-31",
      "start_time": "10:00:00",
      "end_time": "11:00:00"
    },
    "status": "pending",
    "status_display": "Pending",
    "note": "I would like help with Django models.",
    "created_at": "2026-12-29T21:20:34+02:00",
    "updated_at": "2026-12-29T21:20:34+02:00"
  }
]
```

الحالات: `pending`، `confirmed`، `done`، `cancelled`.

## حجز جديد

| الحقل | مطلوب | ملاحظة |
| --- | --- | --- |
| `slot_id` | نعم | رقم موعد متاح بالمستقبل |
| `note` | لا | لحد 1000 حرف |

```cmd
curl -X POST https://Abdullah21.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" -d "{\"slot_id\": 8, \"note\": \"Help with Django\"}"
```

الرد `201` بيرجع الحجز بحالة `pending`. غيّر الرقم `8` لرقم موعد متاح.

تأكيد الحجز وإلغاؤه والتقييم من الموقع نفسه، مش من الـ API.

## الأخطاء

| الرمز | السبب | الرد |
| --- | --- | --- |
| 400 | الموعد محجوز | `["This slot is already booked."]` |
| 400 | `slot_id` ناقص | `{"slot_id": ["This field is required."]}` |
| 400 | بيانات دخول غلط | `{"non_field_errors": ["Unable to log in with provided credentials."]}` |
| 403 | بدون تسجيل دخول | `{"detail": "Authentication credentials were not provided."}` |
| 403 | token غلط | `{"detail": "Invalid token."}` |
| 403 | المستخدم مش طالب | `{"detail": "Only students can access this endpoint."}` |
| 404 | الدورة غير موجودة | `{"detail": "No Course matches the given query."}` |
| 404 | الموعد غير موجود | `{"detail": "No AvailabilitySlot matches the given query."}` |

## الاختبارات

```cmd
python manage.py test api
```