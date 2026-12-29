# توثيق واجهة EduLink REST API

## نظرة عامة

العنوان الأساسي محلياً: `http://127.0.0.1:8000/api/`  
العنوان الأساسي على الإنتاج: `https://Abdullah21.pythonanywhere.com/api/`

تستخدم الواجهة Django REST Framework مع مصادقة الجلسة (Session) ومصادقة التوكن (`Authorization: Token <key>`). لا تتطلّب نقاط الدورات العامة تسجيل الدخول. أما عمليات الحجز فتتطلّب طالباً مسجّل الدخول يملك ملف `Profile` بدور `student` وليس مديراً أعلى (superuser).

## نقاط النهاية

| الطريقة | المسار | الصلاحية | النجاح |
| --- | --- | --- | --- |
| GET | `/api/courses/` | عامة | 200 |
| GET | `/api/courses/{id}/` | عامة | 200 |
| GET | `/api/bookings/` | طالب | 200 |
| POST | `/api/bookings/` | طالب | 201 |
| POST | `/api/auth/token/` | عامة | 200 |

جميع الأمثلة أدناه توضيحية وليست استجابات حيّة مأخوذة من الخادم؛ المعرّفات والتواريخ وروابط الصور والطوابع الزمنية تعتمد على بيانات قاعدة البيانات.

## 1. عرض قائمة الدورات

`GET /api/courses/`

```cmd
curl http://127.0.0.1:8000/api/courses/
```

مثال استجابة (200 OK):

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

تُعاد الدورات المنشورة للمدرّسين المعتمدين فقط، مرتّبة تنازلياً حسب تاريخ الإنشاء والمعرّف. عند عدم وجود نتائج تُعاد مصفوفة فارغة `[]`. جميع حقول الاستجابة للقراءة فقط. السعر سلسلة عشرية وفق إعدادات DRF القياسية، و`image` إما رابط أو `null`. لا يوجد ترقيم صفحي أو بحث عبر معاملات API في العروض المقدّمة.

## 2. عرض تفاصيل الدورة

`GET /api/courses/{id}/`

```cmd
curl http://127.0.0.1:8000/api/courses/1/
```

مثال استجابة (200 OK):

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

لا يُكشف محتوى الدروس أو روابط الفيديو. الدورات غير الموجودة أو غير المنشورة أو غير المؤهّلة تُعيد 404. يُستخدم الاسم الكامل للمدرّس إن وُجد، وإلا يُستخدم اسم المستخدم.

## 3. عرض حجوزات الطالب

`GET /api/bookings/`

سجّل الدخول في `/accounts/login/` كطالب ثم افتح نقطة النهاية في نفس المتصفح؛ تُصادق الطلب ملف تعريف الارتباط للجلسة. تُعاد حجوزات الطالب الحالي فقط، مرتّبة تنازلياً حسب تاريخ الإنشاء والمعرّف.

مثال استجابة (200 OK):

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

حالات الحجز: `pending` و`confirmed` و`cancelled` و`done`. جميع حقول استجابة القائمة للقراءة فقط، وتُعيد القائمة الفارغة `[]`.

## 4. إنشاء حجز

`POST /api/bookings/`

Content-Type: `application/json`

| الحقل | النوع | مطلوب | التحقق |
| --- | --- | --- | --- |
| slot_id | عدد صحيح | نعم | ≥ 1؛ موعد مستقبلي موجود ومؤهّل |
| note | نص | لا | يُسمح بالفراغ؛ يُقتطع الفراغ الزائد؛ بحد أقصى 1000 حرف؛ القيمة الافتراضية سلسلة فارغة |

```json
{
  "slot_id": 8,
  "note": "I would like help with Django models."
}
```

استبدل المعرّف المثال بمعرّف موعد متاح فعلياً في المستقبل. الطالب المصادَق عليه يُحدَّد في الخادم؛ لا يستطيع العميل تعيين الطالب أو حالة الحجز. تُطبّق `BookingService` اعتماد المدرّس وتوفر الموعد وقواعد الحجز. عند النجاح يُعاد 201 Created وكائن الحجز بنفس حقول عنصر GET، بحالة أولية `pending`.

### الاختبار من المتصفح وCSRF

1. شغّل الخادم المحلي بـ `python manage.py runserver`.
2. سجّل الدخول في `http://127.0.0.1:8000/accounts/login/` كطالب.
3. افتح `http://127.0.0.1:8000/api/bookings/` في نفس المتصفح.
4. استخدم نموذج POST في واجهة DRF القابلة للتصفّح بمعرّف موعد متاح وملاحظة اختيارية.
5. تحقّق من 201 ثم حدّث قائمة GET.

لإرسال POST برمجياً باستخدام مصادقة الجلسة، أرسل ملف جلسة المصادقة وملف CSRF وترويسة `X-CSRFToken` المطابقة. لا تشارك ملفات الجلسة أو التوكنات الحقيقية. قالب لأوامر Windows CMD (استبدل جميع العناصر النائبة بقيم من جلستك المحلية المصادَق عليها):

```cmd
curl -X POST http://127.0.0.1:8000/api/bookings/ -H "Content-Type: application/json" -H "X-CSRFToken: YOUR_CSRF_TOKEN" -b "sessionid=YOUR_SESSION_ID; csrftoken=YOUR_CSRF_COOKIE" -d "{\"slot_id\":8,\"note\":\"Django help\"}"
```

## 5. الحصول على توكن API (ميزة إضافية)

`POST /api/auth/token/`

Content-Type: `application/x-www-form-urlencoded` أو `application/json`

```json
{"username": "student_demo", "password": "EduLink@2027"}
```

استجابة النجاح (200 OK):

```json
{"token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"}
```

بيانات الدخول غير الصحيحة تُعيد `400 Bad Request`. أرسل التوكن في ترويسة `Authorization` للطلبات التي تتطلب مصادقة:

```cmd
curl http://127.0.0.1:8000/api/bookings/ -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

## رموز حالة HTTP والأخطاء

| الرمز | المعنى |
| --- | --- |
| 200 | استرجاع ناجح |
| 201 | تم إنشاء الحجز |
| 400 | مدخلات غير صالحة أو مخالفة لقاعدة تجارية |
| 403 | الوصول مرفوض أو فشل CSRF |
| 404 | الدورة أو الموعد غير موجود |
| 405 | طريقة HTTP غير مدعومة |

مثال توضيحي لخطأ التحقق عند غياب `slot_id` (400):

```json
{"slot_id": ["This field is required."]}
```

مثال توضيحي لخطأ صلاحية الدور (403):

```json
{"detail": "Only students can access this endpoint."}
```

مثال توضيحي لموعد محجوز مسبقاً (400):

```json
["This slot is already booked."]
```

قد تُعاد أخطاء القواعد التجارية كمصفوفة أو ككائن مفاتيح حقول، لأن أخطاء تحقق Django تُحوّل إلى أخطاء تحقق DRF. تعتمد الرسائل الدقيقة على نوع الفشل وإعدادات الإطار. أما تحديث الحجوزات وإلغاؤها وإنهاؤها والتقييمات فتُدار عبر تطبيق الويب لا عبر نقاط API هذه. كما قد يوفّر DRF تلقائياً الطريقتين HEAD وOPTIONS.

## التنفيذ والأمان

- `api/serializers.py`: سبعة مسلسلات للدورات والفئات وملخصات الدروس والمواعيد والحجوزات.
- `api/views.py`: ثلاثة عروض عامة؛ تصفية الدورات المنشورة وتصفية الحجوزات خاصة بالطالب الحالي.
- `api/permissions.py`: إذن مخصّص `IsStudent`.
- `api/urls.py`: ثلاثة أنماط عناوين مسماة مركّبة تحت `/api/`.
- تستفيد استعلامات الدورات من `select_related` و`Count` وPreload للدروس في التفاصيل.
- تستفيد استعلامات الحجوزات من تحميل المواعيد والمدرّسين المرتبطين.
- يُفوَّض إنشاء الحجز إلى `BookingService` المشتركة ذات المعاملة الآمنة.
- تستبعد المسلسلات العامة بيانات التواصل الخاصة ومحتوى الدروس المحمي.

## التحقق الآلي

```cmd
python manage.py test api -v 1
```

تحتوي مجموعة اختبارات API على 108 اختبارات تغطي الدورات والحجوزات ومصادقة التوكن والأمان وأداء الاستعلامات. اجتاز الاختبار النهائي الشامل للمشروع 772 اختباراً على MySQL و772 على SQLite. عدد استعلامات API المسجّل عند التوسيع: قائمة الدورات 1 ← 1، تفاصيل الدورة 2 ← 2، قائمة الحجوزات 1 ← 1. هذه قياسات خاصة بالاختبارات وليست إجمالي طلبات الإنتاج.

ما زال النشر العام والتحقق من HTTPS الحيّ قيد الانتظار.
