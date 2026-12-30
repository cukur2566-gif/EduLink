# EduLink

  موقع تعليمي مبني بـ Django، الطالب بيقدر يسجل فيه بدورات مسجلة، وإذا احتاج شرح إضافي بيحجز حصة خصوصية مع مدرّس.

رابط الموقع: https://Abdullah21.pythonanywhere.com

## المحتويات

- شو بيعمل الموقع
- التقنيات
- هيكلة المشروع
- حسابات للتجربة
- التشغيل
- API
- قواعد العمل وحالة الحجز
- قاعدة البيانات
- صور من الموقع


## شو بيعمل الموقع

الطالب بيتصفح الدورات ويبحث فيها، بيسجل، بيحضر الدروس وبيشوف نسبة تقدمه. بيقدر يضيف دورات للمفضلة، يحجز أو يلغي حصة، ويقيّم المدرّس بعد ما تخلص الحصة.

المدرّس لازم يعتمده المدير أول. بعدها بيضيف دوراته ودروسه ومواعيده، وبيقبل الحجوزات أو يرفضها.

المدير بيعتمد المدرّسين وبيدير التصنيفات من لوحة Django.

وضفت كمان محادثة بين الطالب والمدرّس، إشعارات، رسوم بيانية للمدرّس، و Token للـ API.

## التقنيات

- Python و Django 5.2
- Django REST Framework
- MySQL للتطوير المحلي، و SQLite على PythonAnywhere
- Bootstrap 5 و Chart.js
- Git و GitHub

## هيكلة المشروع

```
EduLink/
├── accounts/        التسجيل والدخول والصلاحيات ولوحات التحكم
├── courses/         الدورات والدروس والتقدم والمفضلة
├── tutoring/        المواعيد والحجوزات والتقييمات
├── api/             واجهة REST
├── chat/            المحادثة
├── notifications/   الإشعارات
├── config/          إعدادات المشروع
├── templates/       صفحات HTML
├── static/          CSS والصور
├── docs/            التوثيق و ERD
├── deployment/      ملفات النشر
└── manage.py
```

## حسابات للتجربة

- طالب: `student_demo` / `EduLink@2027`
- مدرّس: `tutor_demo` / `EduLink@2027`
- المدير: `Abdullah`، 

## التشغيل

```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

بتحتاج Python و MySQL Server و Git. بعدها اعمل قاعدة بيانات MySQL:

```sql
CREATE DATABASE edulink CHARACTER SET utf8mb4;
CREATE USER 'edulink_user'@'localhost' IDENTIFIED BY 'YOUR_PASSWORD';
GRANT ALL PRIVILEGES ON edulink.* TO 'edulink_user'@'localhost';
GRANT ALL PRIVILEGES ON test_edulink.* TO 'edulink_user'@'localhost';
```

وعبّي `SECRET_KEY` و `DB_PASSWORD` في ملف `.env`، وشغّل:

```cmd
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```
## API

- `GET /api/courses/` الدورات المنشورة
- `GET /api/courses/{id}/` تفاصيل دورة
- `GET /api/bookings/` حجوزات الطالب
- `POST /api/bookings/` حجز جديد
- `POST /api/auth/token/` للحصول على token

مثال:

```cmd
curl https://Abdullah21.pythonanywhere.com/api/courses/

curl -X POST https://Abdullah21.pythonanywhere.com/api/auth/token/ -d "username=student_demo&password=EduLink@2027"

curl https://Abdullah21.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN"
```

باقي التفاصيل في `docs/API.md`.

## قواعد العمل وحالة الحجز

- المدرّس غير المعتمد ما بيظهر للطلاب وما بينحجز عنده.
- الطالب ما بيسجل بنفس الدورة مرتين.
- نسبة التقدم = الدروس المكتملة ÷ عدد الدروس × 100.
- الموعد لازم يكون بالمستقبل ونهايته بعد بدايته، وما يتداخل مع موعد تاني لنفس المدرّس.
- الموعد بينحجز مرة وحدة، وبيرجع متاح إذا انلغى الحجز.
- التقييم بعد انتهاء الحصة فقط، ومرة وحدة لكل حجز.
- كل مستخدم بيتعامل مع بياناته بس.

### حالة الحجز

بيبدأ `pending`، المدرّس بيحوله `confirmed`، وبعد انتهاء الحصة `done`. الإلغاء ممكن قبل الحصة. أي انتقال تاني مرفوض.

## قاعدة البيانات

![ERD](docs/erd/edulink_erd.png)

## صور من الموقع

![قائمة الدورات](docs/screenshots/public/01-course-list.png)

![صفحة المدرّس](docs/screenshots/public/04-tutor-detail.png)

![تقدم الطالب](docs/screenshots/student/03-course-progress.png)

![لوحة المدرّس](docs/screenshots/tutor/01-dashboard.png)
