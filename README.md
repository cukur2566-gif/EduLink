# EduLink

منصة تعليم إلكتروني مبنية بـ Django تجمع بين **الدورات المسجّلة** و**الحصص الخصوصية المباشرة** مع مدرّسين معتمدين.

- **الطالب:** يتصفّح الدورات (بحث، تصفية بالفئة، ترقيم صفحي)، يسجّل فيها، يدرس الدروس ويتابع نسبة التقدّم، يحفظ المفضلة في الجلسة، يحجز الحصص أو يلغيها، يتحادث مع المدرّس، يستقبل الإشعارات، ويقيّم الحصص المكتملة.
- **المدرّس:** بعد اعتماده من المدير يدير دوراته ودروسه، ينشر الدورات، يضبط مواعيد متاحيته، يقبل الحجوزات أو يرفضها أو ينهيها، ويتحادث مع الطلاب ويطّلع على إحصاءات ورسوم لوحة التحكم.
- **المدير:** يعتمد المدرّسين عبر إجراء مخصّص، ويدير الفئات وجميع سجلات المنصة من لوحة إدارة Django المخصّصة.

**المزايا الإضافية:** محادثة مرتبطة بالحجز، مصادقة بالتوكن للـ API، رسوم Chart.js في لوحة المدرّس، إشعارات داخل الموقع، وصفحتا خطأ مخصّصتان (403 و404).

## التقنيات

Python 3 · Django 5.2 · Django REST Framework 3.18 · MySQL (التطوير المحلي) / SQLite (النشر) · Bootstrap 5 · Chart.js · Git

الإصدارات الدقيقة في `requirements.txt`.

## تشغيل المشروع محلياً

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

اضبط `SECRET_KEY` وبيانات MySQL في `.env`، ثم أنشئ قاعدة البيانات ومن المستخدم المخوّل:

```sql
CREATE DATABASE edulink CHARACTER SET utf8mb4;
CREATE USER 'edulink_user'@'localhost' IDENTIFIED BY 'YOUR_PASSWORD';
GRANT ALL PRIVILEGES ON edulink.* TO 'edulink_user'@'localhost';
GRANT ALL PRIVILEGES ON test_edulink.* TO 'edulink_user'@'localhost';
```

```dotenv
SECRET_KEY=YOUR_GENERATED_SECRET
DEBUG=True
PRODUCTION=False
ALLOWED_HOSTS=localhost,127.0.0.1
DB_ENGINE=django.db.backends.mysql
DB_NAME=edulink
DB_USER=edulink_user
DB_PASSWORD=YOUR_PASSWORD
DB_HOST=127.0.0.1
DB_PORT=3306
DEMO_PASSWORD=EduLink@2027
# اختياري: كلمة مرور خاصة للمدير لا تُنشر في المستودع
# ADMIN_PASSWORD=YOUR_PRIVATE_ADMIN_PASSWORD
```

ولّد مفتاحاً سرياً بـ:

```cmd
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

ثم شغّل:

```cmd
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

افتح http://127.0.0.1:8000/ ولوحة الإدارة http://127.0.0.1:8000/admin/.

النشر الحي: https://Abdullah21.pythonanywhere.com (PythonAnywhere + SQLite، `DEBUG=False` و`PRODUCTION=True`)؛ خطوات النشر وملفات WSGI و`.env` في `deployment/README.md`.

## حسابات العرض

تُنشأ تلقائياً بـ `python manage.py seed_demo_data`:

| الدور | اسم المستخدم | كلمة المرور |
| --- | --- | --- |
| المدير | `Abdullah` | كلمة مرور خاصة تُسلَّم للمهندس مباشرة (`ADMIN_PASSWORD`) ولا تُنشر في المستودع العام |
| مدرّس معتمد | `tutor_demo` | `EduLink@2027` |
| طالب | `student_demo` | `EduLink@2027` |

لا يعيد الأمر تعيين كلمة مرور المدير عند تكراره ما لم يُحدَّد `ADMIN_PASSWORD` أو `--admin-password`.  
يُنشئ الأمر أيضاً فئات ودورة منشورة بـ 3 دروس وتسجيلاً ومواعيد متاحة لمدة 60 يوماً قادماً وحجوزات وتقييماً، ويمكن تكراره بأمان.

## واجهة REST API

العنوان الأساسي محلياً: `http://127.0.0.1:8000/api/`  
العنوان الأساسي على الإنتاج: `https://Abdullah21.pythonanywhere.com/api/`

| الطريقة | المسار | الصلاحية |
| --- | --- | --- |
| GET | `/api/courses/` | عامة |
| GET | `/api/courses/{id}/` | عامة |
| GET | `/api/bookings/` | طالب (حجوزاته فقط) |
| POST | `/api/bookings/` | طالب |
| POST | `/api/auth/token/` | عامة (الحصول على توكن) |

أمثلة:

```cmd
curl http://127.0.0.1:8000/api/courses/
curl http://127.0.0.1:8000/api/courses/1/
curl -X POST http://127.0.0.1:8000/api/auth/token/ -d "username=student_demo&password=EduLink@2027"
curl http://127.0.0.1:8000/api/bookings/ -H "Authorization: Token YOUR_TOKEN"
curl -X POST http://127.0.0.1:8000/api/bookings/ -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" -d "{\"slot_id\":1,\"note\":\"Help with Django models\"}"
```

التفاصيل الكاملة ورموز الحالة في `docs/API.md`.

## مخطط قاعدة البيانات

![مخطط علاقات EduLink](docs/erd/edulink_erd.png)

[صيغة SVG](docs/erd/edulink_erd.svg) · [ملف DBML](docs/erd/edulink.dbml)

## الاختبارات

```cmd
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

اجتازت 774 اختباراً على MySQL و774 على SQLite دون فشل (بما فيها اختبارات الأعمال BR-1..BR-10، والـ API، وأداء الاستعلامات، وبيانات العرض).

## الروابط

- الموقع المنشور: https://Abdullah21.pythonanywhere.com
- الكود: https://github.com/cukur2566-gif/EduLink
- توثيق المشروع: `docs/EDULINK_DOCUMENTATION.md`
- دليل النشر: `deployment/README.md`

**المؤلف:** عبدالله الكرد (Abdullah Elkurd) — الرقم الجامعي 120231200 — الجامعة الإسلامية.
