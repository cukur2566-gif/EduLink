# EduLink 🎓

**منصة تعليم إلكتروني تربط الطلاب بالمدرّسين وتسهّل عملية التعلّم وحجز الدروس الخصوصية.**

مشروع مادة **برمجة الويب المتقدمة**، تم تطويره باستخدام Python وDjango.

🌐 **رابط الموقع:** [EduLink](https://Abdullah21.pythonanywhere.com)

---

## 📌 فكرة المشروع

EduLink منصة تعليمية إلكترونية بتوفر للطلاب إمكانية التسجيل في الدورات التعليمية المسجلة ومتابعة تقدمهم، بالإضافة إلى حجز حصص خصوصية مع المدرّسين للحصول على شرح إضافي.

المنصة بتجمع بين التعليم المسجل والتعليم المباشر، وبتوفر بيئة منظمة للتواصل بين الطلاب والمدرّسين وإدارة العملية التعليمية.

## ✨ المميزات الرئيسية

### 👨‍🎓 الطالب
- إنشاء حساب وتسجيل الدخول.
- تصفح الدورات والبحث عنها والتصفية حسب الفئة مع الترقيم الصفحي.
- التسجيل في الدورات التعليمية.
- مشاهدة الدروس ومتابعة نسبة التقدّم.
- إضافة الدورات إلى المفضلة (مخزّنة في الجلسة).
- تصفح المدرّسين المعتمدين وتقييماتهم.
- حجز الحصص الخصوصية وإلغاء الحجوزات.
- تقييم المدرّس بعد انتهاء الحصة فقط.
- التواصل مع المدرّس من خلال المحادثات.
- استقبال الإشعارات ومتابعة التحديثات.

### 👨‍🏫 المدرّس
- إدارة الملف الشخصي.
- إضافة الدورات والدروس وتعديلها بعد الاعتماد.
- تحديد المواعيد المتاحة للحصص الخصوصية.
- قبول الحجوزات أو رفضها أو إنهاؤها.
- متابعة حجوزات الطلاب.
- التواصل مع الطلاب.
- عرض الإحصائيات والرسوم البيانية (Chart.js) الخاصة بالأداء.

### 🛡️ المدير
- إدارة المستخدمين والصلاحيات.
- مراجعة طلبات المدرّسين واعتمادهم عبر إجراء مخصّص في لوحة الإدارة.
- إدارة تصنيفات الدورات.
- متابعة بيانات المنصة من خلال لوحة إدارة Django المخصّصة.

**مزايا إضافية:** محادثة مرتبطة بالحجز، مصادقة بالتوكن للـ API، إشعارات داخل الموقع، وصفحتا خطأ مخصّصتان (403 و404).

## 🛠️ التقنيات المستخدمة

| التقنية | الاستخدام |
|---|---|
| Python | لغة البرمجة الأساسية (3.11 فأحدث) |
| Django 5.2 | تطوير الموقع والـ Backend |
| Django REST Framework | بناء REST API |
| MySQL | قاعدة بيانات التطوير المحلي |
| SQLite | قاعدة بيانات بيئة النشر |
| HTML & CSS | بناء صفحات الموقع |
| Bootstrap 5 | تصميم الواجهات المتجاوبة |
| Chart.js | الرسوم البيانية والإحصائيات |
| JavaScript | التفاعل داخل صفحات الموقع |
| Git & GitHub | إدارة الإصدارات وحفظ الكود |

الإصدارات الدقيقة في `requirements.txt`.

## 📁 هيكلة المشروع

```text
EduLink/
│
├── accounts/        # التسجيل وتسجيل الدخول والصلاحيات والـ Middleware
├── courses/         # الدورات والدروس والتقدّم والمفضلة
├── tutoring/        # المواعيد والحجوزات والتقييمات
├── api/             # واجهة REST API
├── chat/            # المحادثات بين الطلاب والمدرّسين
├── notifications/   # نظام الإشعارات
├── config/          # إعدادات المشروع الرئيسية
├── templates/       # صفحات HTML الموروثة وصفحات الخطأ
├── static/          # ملفات CSS وJavaScript والصور
├── docs/            # التوثيق ومخطط قاعدة البيانات
├── deployment/      # ملفات وإعدادات النشر
├── requirements.txt # مكتبات ومتطلبات المشروع
├── manage.py        # أداة إدارة Django
└── README.md        # توثيق المشروع
```

## 🔐 حسابات التجربة

يمكن استخدام الحسابات التالية لتجربة الموقع (تُنشأ تلقائياً بـ `python manage.py seed_demo_data`):

| نوع الحساب | اسم المستخدم | كلمة المرور |
|---|---|---|
| طالب | `student_demo` | `EduLink@2027` |
| مدرّس معتمد | `tutor_demo` | `EduLink@2027` |
| مدير | `Abdullah` | يتم توفير كلمة المرور بشكل منفصل |

## ⚙️ تشغيل المشروع محلياً

### المتطلبات

- Python 3.11 أو أحدث (متوافق مع Django 5.2).
- MySQL Server.
- Git.

### 1. تحميل المشروع

```cmd
git clone https://github.com/cukur2566-gif/EduLink.git
cd EduLink
```

### 2. إنشاء وتفعيل البيئة الافتراضية

```cmd
python -m venv venv
venv\Scripts\activate
```

### 3. تثبيت المكتبات

```cmd
pip install -r requirements.txt
```

### 4. إعداد متغيرات البيئة

```cmd
copy .env.example .env
```

افتح ملف `.env` وأدخل القيم المناسبة، ومنها:

- `SECRET_KEY`
- `DB_PASSWORD`
- إعدادات قاعدة البيانات.

ولّد مفتاحاً سرياً بـ:

```cmd
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. إنشاء قاعدة بيانات MySQL

نفّذ الأوامر التالية من MySQL:

```sql
CREATE DATABASE edulink
CHARACTER SET utf8mb4;

CREATE DATABASE test_edulink
CHARACTER SET utf8mb4;

CREATE USER 'edulink_user'@'localhost'
IDENTIFIED BY 'YOUR_PASSWORD';

GRANT ALL PRIVILEGES ON edulink.*
TO 'edulink_user'@'localhost';

GRANT ALL PRIVILEGES ON test_edulink.*
TO 'edulink_user'@'localhost';

FLUSH PRIVILEGES;
```

### 6. تشغيل migrations وتجهيز البيانات

```cmd
python manage.py migrate
python manage.py seed_demo_data
```

### 7. تشغيل السيرفر

```cmd
python manage.py runserver
```

افتح الموقع محلياً:

`http://127.0.0.1:8000/`

### 8. تشغيل الاختبارات

```cmd
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

اجتاز المشروع **774 اختباراً** على MySQL و**774** على SQLite دون فشل (قواعد العمل، الـ API، أداء الاستعلامات، وبيانات العرض).

## 🔌 REST API

يوفر المشروع API للتعامل مع بعض وظائف المنصة.

العنوان الأساسي محلياً: `http://127.0.0.1:8000/api/`  
العنوان الأساسي على الإنتاج: `https://Abdullah21.pythonanywhere.com/api/`

| Method | Endpoint | الصلاحية | الوصف |
|---|---|---|---|
| GET | `/api/courses/` | عامة | عرض الدورات المنشورة |
| GET | `/api/courses/{id}/` | عامة | تفاصيل دورة مع دروسها |
| GET | `/api/bookings/` | طالب | عرض حجوزات الطالب |
| POST | `/api/bookings/` | طالب | إنشاء حجز جديد |
| POST | `/api/auth/token/` | عامة | الحصول على Token |

### مثال: عرض الدورات

```bash
curl https://Abdullah21.pythonanywhere.com/api/courses/
```

### مثال: الحصول على Token

```bash
curl -X POST \
https://Abdullah21.pythonanywhere.com/api/auth/token/ \
-d "username=student_demo&password=EduLink@2027"
```

### مثال: عرض الحجوزات باستخدام Token

```bash
curl https://Abdullah21.pythonanywhere.com/api/bookings/ \
-H "Authorization: Token YOUR_TOKEN"
```

### مثال: إنشاء حجز باستخدام Token

```bash
curl -X POST \
https://Abdullah21.pythonanywhere.com/api/bookings/ \
-H "Authorization: Token YOUR_TOKEN" \
-H "Content-Type: application/json" \
-d "{\"slot_id\":1,\"note\":\"Help with Django models\"}"
```

### المصادقة والصلاحيات

- بعض endpoints متاحة للزوار بدون تسجيل دخول.
- العمليات الخاصة بالحجوزات تتطلب مصادقة الطالب.
- يتم استخدام Session أو Token (`Authorization: Token <key>`) للمصادقة.
- يتم التحقق من صلاحيات المستخدم قبل تنفيذ العمليات.

للمزيد من التفاصيل راجع:

`docs/API.md`

## 📋 قواعد العمل (Business Rules)

تم تطبيق جميع القواعد BR-1 إلى BR-10 في الكود (Model / Form / Service / View) وليس بإخفاء الأزرار فقط:

1. **BR-1:** المدرّس غير المعتمد لا يظهر للطلاب ولا يستقبل حجوزات.
2. **BR-2:** لا يستطيع الطالب التسجيل في الدورة نفسها أكثر من مرة.
3. **BR-3:** نسبة التقدّم = (الدروس المكتملة ÷ إجمالي الدروس) × 100.
4. **BR-4:** يجب أن يكون الموعد في المستقبل، وأن يكون وقت النهاية بعد وقت البداية.
5. **BR-5:** لا يُسمح بوجود مواعيد متداخلة للمدرّس نفسه.
6. **BR-6:** لا يمكن حجز الموعد أكثر من مرة، ولا يمكن حجز موعد بدأ أو انتهى، ويعود متاحاً عند إلغاء الحجز.
7. **BR-7:** انتقالات الحجز مقيّدة بالمسارات المسموحة فقط، وأي انتقال آخر يُرفض برسالة واضحة.
8. **BR-8:** لا يمكن تقييم المدرّس إلا بعد أن تصبح الحالة `done`، وبتقييم واحد لكل حجز.
9. **BR-9:** صلاحيات الأدوار: الطالب وحده يسجّل ويحجز ويقيّم، والمدرّس وحده ينشئ الدورات والمواعيد.
10. **BR-10:** كل مستخدم يتعامل مع بياناته فقط: المدرّس يعدّل دوراته ومواعيده، والطالب يرى حجوزاته فقط.

### حالات الحجز (Booking Status)

| الحالة | المعنى |
|---|---|
| `pending` | الحجز بانتظار رد المدرّس |
| `confirmed` | تم تأكيد الحجز |
| `done` | انتهت الحصة |
| `cancelled` | تم إلغاء الحجز أو رفضه |

الانتقالات المسموحة: `pending → confirmed` (المدرّس)، `pending → cancelled` (الطالب أو المدرّس)، `confirmed → done` (المدرّس بعد انتهاء الموعد)، `confirmed → cancelled` (الطالب أو المدرّس قبل بدء الموعد). وأي انتقال آخر يُرفض.

## 🗄️ قاعدة البيانات (Database)

تم تصميم قاعدة بيانات EduLink لتنظيم جميع العمليات داخل المنصة، وتشمل المستخدمين والملفات الشخصية والدورات والدروس والتسجيلات والمواعيد والحجوزات والتقييمات والمحادثات والإشعارات.

### Entity Relationship Diagram (ERD)

يوضح المخطط التالي الجداول والعلاقات بينها داخل قاعدة البيانات:

![EduLink Database ERD](docs/erd/edulink_erd.png)

يمكن الاطلاع على ملفات التصميم أيضاً:

- [ERD بصيغة SVG](docs/erd/edulink_erd.svg)
- [Database Schema بصيغة DBML](docs/erd/edulink.dbml)

## 🖼️ صور من الموقع (Screenshots)

توضح الصور التالية أهم صفحات EduLink والواجهات المتاحة لكل نوع من المستخدمين.

### الصفحة العامة (Public Pages)

| قائمة الدورات | تفاصيل الدورة |
|---|---|
| ![Course List](docs/screenshots/public/01-course-list.png) | ![Course Detail](docs/screenshots/public/02-course-detail.png) |

| قائمة المدرّسين | تفاصيل المدرّس |
|---|---|
| ![Tutor List](docs/screenshots/public/03-tutor-list.png) | ![Tutor Detail](docs/screenshots/public/04-tutor-detail.png) |

| تسجيل الدخول | إنشاء حساب |
|---|---|
| ![Login](docs/screenshots/public/05-login.png) | ![Register](docs/screenshots/public/06-register.png) |

### لوحة الطالب (Student Dashboard)

| لوحة الطالب | دوراتي |
|---|---|
| ![Student Dashboard](docs/screenshots/student/01-student-dashboard.png) | ![My Courses](docs/screenshots/student/02-my-courses.png) |

| تقدم الدورة | تفاصيل الدرس |
|---|---|
| ![Course Progress](docs/screenshots/student/03-course-progress.png) | ![Lesson Detail](docs/screenshots/student/04-lesson-detai.png) |

| المفضلة | حجوزاتي |
|---|---|
| ![Favorites](docs/screenshots/student/05-favorites.png) | ![My Bookings](docs/screenshots/student/06-my-bookings.png) |

| تفاصيل الحجز | حجز مكتمل |
|---|---|
| ![Booking Detail](docs/screenshots/student/07-booking-detail.png) | ![Completed Booking](docs/screenshots/student/08-completed-booking.png) |

![Student Profile](docs/screenshots/student/09-student-profile.png)

### لوحة المدرّس (Tutor Dashboard)

| لوحة المدرّس | إدارة الدورات |
|---|---|
| ![Tutor Dashboard](docs/screenshots/tutor/01-dashboard.png) | ![Tutor Courses](docs/screenshots/tutor/02-courses.png) |

![Tutor Bookings](docs/screenshots/tutor/03-bookings.png)

### لوحة المدير (Admin Dashboard)

![Admin Dashboard](docs/screenshots/admin/01-dashboard.png)

### REST API

| الدورات | الحجوزات |
|---|---|
| ![API Courses](docs/screenshots/api/01-courses.png) | ![API Bookings](docs/screenshots/api/02-bookings.png) |

## 🚀 النشر (Deployment)

تم نشر المشروع على منصة **PythonAnywhere**، ويمكن الوصول إليه من خلال الرابط:

🌐 [https://Abdullah21.pythonanywhere.com](https://Abdullah21.pythonanywhere.com)

يستخدم المشروع:

- MySQL في بيئة التطوير المحلي.
- SQLite في بيئة النشر على PythonAnywhere مع `DEBUG=False` و`PRODUCTION=True`.

خطوات النشر التفصيلية في `deployment/README.md`.

## 👨‍💻 معلومات المشروع

| البيان | التفاصيل |
|---|---|
| اسم المشروع | EduLink |
| التخصص | حوسبة الويب (Web Computing) |
| الجامعة | الجامعة الإسلامية بغزة |
| المساق | برمجة الويب المتقدمة |
| العام الدراسي | 2026–2027 |

---

**EduLink — Learn, Connect, and Grow.** 🎓

مشروع تعليمي يهدف إلى تسهيل الوصول إلى المعرفة وربط الطلاب بالمدرّسين ضمن منصة واحدة.
