# EduLink — توثيق المشروع

**برمجة الويب المتقدمة · Django**  
كلية تكنولوجيا المعلومات — الجامعة الإسلامية  
العام الدراسي 2026–2027

| الحقل | القيمة |
| --- | --- |
| اسم الطالب | عبدالله الكرد (Abdullah Elkurd) |
| الرقم الجامعي | 120231200 |
| رابط الموقع | https://Abdullah21.pythonanywhere.com |
| رابط كود GitHub | https://github.com/cukur2566-gif/EduLink |
| موعد التسليم النهائي | 5 يناير 2027 |

## 1. فكرة المشروع

EduLink منصة تعليمية إلكترونية متكاملة تجمع نمطي تعلّم في تطبيق ويب واحد مبني بـ Django وقاعدة بيانات علائقية:

1. **الدورات المسجّلة ذاتية التعلّم** — يتصفّح الطالب الدورات المنشورة مع البحث والتصفية حسب الفئة والترقيم الصفحي، ويسجّل مرة واحدة، ويدرس الدروس بالترتيب، ويحدّد الدروس المكتملة، ويتابع شريط تقدّم يُحسب برمجياً: `(الدروس المكتملة ÷ إجمالي الدروس) × 100`.
2. **الحصص الخصوصية المباشرة** — يتصفّح الطالب المدرّسين المعتمدين وتقييماتهم، ويحجز موعداً متاحاً في المستقبل، ويتابع دورة حياة الحجز (`pending → confirmed → done`، مع إمكانية `cancelled` وفق شروط محدّدة)، ويتحادث مع المدرّس بخصوص الحجز، ويترك تقييماً واحداً بعد الإكمال.

النمطان متكاملان: إذا واجه الطالب صعوبة في درس ضمن دورة، يمكنه حجز حصة خصوصية مع المدرّس لشرحه، كما يوسّع المدرّسون نطاقهم بنشر الدورات وتحويل طلابها إلى حصص مباشرة.

## 2. الأدوار والصلاحيات

| الدور | الصلاحيات |
| --- | --- |
| الزائر | تصفّح الدورات المنشورة والمدرّسين المعتمدين، إنشاء حساب وتسجيل الدخول، ويُحوّل إلى صفحة الدخول عند محاولة تنفيذ إجراءات الطالب أو المدرّس. |
| الطالب | التسجيل في الدورات، عرض الدروس والتقدّم، حفظ المفضلة في الجلسة، تصفّح المدرّسين المعتمدين، حجز الحصص أو إلغاؤها، المحادثة، استقبال الإشعارات، وتقييم الحجوزات المكتملة. |
| المدرّس | يُنشأ غير معتمد؛ وبعد اعتماده من المدير: إدارة دوراته ودروسه، نشر الدورات، إدارة مواعيده، تأكيد الحجوزات أو رفضها أو إنهاؤها، المحادثة، استقبال الإشعارات، وعرض إحصاءات ورسوم لوحة التحكم. |
| المدير | اعتماد المدرّسين عبر إجراء مخصّص في لوحة الإدارة، إدارة الفئات، ومتابعة جميع الدورات والتسجيلات والمواعيد والحجوزات والتقييمات والإشعارات والرسائل من لوحة Django المخصّصة. |

تُفرض الفصل بين الأدوار في الكود عبر `login_required` والمُزيّن المخصّص `role_required` / `student_required` / `tutor_required` / `approved_tutor_required`، إضافة إلى فحوص الملكية وأصناف الأذونات في واجهة REST. لا يستطيع أي دور الوصول إلى صفحات أو سجلات دور آخر.

## 3. تصميم قاعدة البيانات

يقسم المشروع إلى تطبيقات Django منفصلة: `accounts` و`courses` و`tutoring` و`api` و`notifications` و`chat`. ويُعرّف عشرة نماذج تطبيقية بعلاقات واحد لواحد وواحد إلى متعدد ومتعدد إلى متعدد:

| التطبيق | النموذج | الحقول والعلاقات الأساسية |
| --- | --- | --- |
| accounts | `Profile` | علاقة واحد لواحد مع `User`؛ `role`، `is_approved`، `specialization`، `hourly_rate`، `last_activity` |
| courses | `Category` | `name`، `description`؛ علاقة واحد إلى متعدد مع `Course` |
| courses | `Course` | مفتاح خارجي إلى المدرّس (`User`) وإلى `Category`؛ `title`، `description`، `level`، `price`، `is_published` |
| courses | `Lesson` | مفتاح خارجي إلى `Course`؛ `title`، `content`، `order` (فريد لكل دورة) |
| courses | `Enrollment` | مفتاح خارجي إلى الطالب (`User`) وإلى `Course` (زوج فريد)؛ علاقة متعدد إلى متعدد `completed_lessons` مع `Lesson` |
| tutoring | `AvailabilitySlot` | مفتاح خارجي إلى المدرّس؛ `date`، `start_time`، `end_time`؛ في المستقبل وغير متداخل |
| tutoring | `Booking` | مفتاح خارجي إلى الطالب وإلى `AvailabilitySlot`؛ `status` (`pending`، `confirmed`، `cancelled`، `done`)، `note` |
| tutoring | `Review` | علاقة واحد لواحد مع `Booking`؛ `rating` (من 1 إلى 5)، `comment` |
| notifications | `Notification` | مفتاح خارجي إلى `User` واختياري إلى `Booking`؛ `kind`، `message`، `is_read` |
| chat | `ChatMessage` | مفتاح خارجي إلى `Booking` وإلى `User`؛ `body`، `is_read` |

مخطط العلاقات متوفر في `docs/erd/edulink_erd.png` (وبصيغتَي SVG وDBML). قاعدة بيانات التطوير المحلي هي **MySQL**، أما النشر على PythonAnywhere فيستخدم **SQLite** كما تتطلّب بيئة الاستضافة.

## 4. القواعد التجارية (BR-1 إلى BR-10)

كل قاعدة مُطبّقة في النماذج (Models) أو نماذج التحقق (Forms) أو الخدمات أو العروض (Views)، وليس بإخفاء الأزرار في القوالب فقط:

- **BR-1** — يُستبعد المدرّسون غير المعتمدين من الدليل العام وظهور الدورات وإنشاء الحجوزات.
- **BR-2** — قيد التفرد على `(student, course)` مع فحوص خدمة التسجيل يمنع التسجيل المكرر.
- **BR-3** — نسبة التقدّم = الدروس المكتملة ÷ إجمالي الدروس × 100 (0% للدورات بلا دروس).
- **BR-4** — يجب أن يكون الموعد في المستقبل وبأن `end_time > start_time` (تحقق النموذج و`clean()` وقيد التحقق في قاعدة البيانات).
- **BR-5** — تُرفض المواعيد المتداخلة لنفس المدرّس مع قفل ضمن معاملة (Transaction).
- **BR-6** — الحجز غير الملغى يشغل موعده مرة واحدة؛ والإلغاء يحرّر الموعد إذا لم يبدأ بعد. لا يمكن حجز موعد بدأ أو انتهى.
- **BR-7** — يُسمح فقط بالانتقالات `pending → confirmed` و`pending → cancelled` و`confirmed → done` و`confirmed → cancelled` مع قيود على الفاعل والوقت، وتُرفض أي انتقالات أخرى برسائل خطأ واضحة.
- **BR-8** — يتطلّب التقييم حجزاً بحالة `done`، تقييم واحد لكل حجز، ودرجة من 1 إلى 5.
- **BR-9** — الطالب فقط يسجّل ويحجز ويقيّم، والمدرّس المعتمد فقط ينشئ الدورات والدروس والمواعيد.
- **BR-10** — فحوص الملكية تضمن أن المدرّس يدير دوراته ومواعيده فقط، وأن الطالب يرى حجوزاته وتقييماته وإشعاراته ومحادثاته فقط.

## 5. التنفيذ التقني

- **القوالب** موروثة من `base.html` مع شريط تنقل يتغيّر حسب الدور وتذييل و`{% block content %}`، وفلاتر مدمجة (`|date`، `|length`، `|truncatewords`، `|floatformat`)، وفلاتر مخصّصة في `courses/templatetags/course_filters.py` (`course_price`، `progress_percent`، `level_badge`).
- **الملفات الثابتة** منظّمة في `static/css/style.css` و`static/images/logo.svg`، مع Bootstrap 5 وأيقونات Bootstrap وتصميم متجاوب وChart.js في لوحة المدرّس.
- **عروض دالية (Function-based views)** تعالج GET/POST، وعناوين URL مسماة تُستخدم بـ `{% url %}`، ونماذج مع تحقق وحماية CSRF، ورسائل نجاح وخطأ واضحة للمستخدم عبر `messages`.
- **المصادقة** تشمل إنشاء الحساب وتسجيل الدخول والخروج و`login_required` والمُزيّن المخصّص `role_required`، و`LastActivityMiddleware` الذي يسجّل `last_activity`.
- **استخدام الجلسة (Session)** لحفظ معرّفات الدورات المفضّلة (`courses/favorites.py`).
- **لوحة إدارة مخصّصة** بـ `list_display` و`search_fields` و`list_filter` وإجراءَي `Approve selected tutors` / `Unapprove selected tutors`.
- **واجهة REST API (DRF)** بمسلسلات وأذونات ومصادقة جلسة وتوكن: `GET /api/courses/` و`GET /api/courses/{id}/` و`GET|POST /api/bookings/` و`POST /api/auth/token/`.
- **المزايا الإضافية** — محادثة طالب–مدرّس محصورة بالحجز، مصادقة بالتوكن، رسوم Chart.js في لوحة المدرّس، وإشعارات داخل الموقع عند قبول/رفض/إلغاء/إنهاء الحجز وعند التقييمات والرسائل.
- **الأمان** — الأسرار تُحمّل من ملف `.env` مستثنى من Git، ومع `DEBUG=False` و`PRODUCTION=True` في النشر (إعادة توجيه HTTPS، ملفات ارتباط آمنة، HSTS، `X_FRAME_OPTIONS=DENY`)، إضافة إلى أقفال المعاملات لضمان السلامة عند التزامن.

## 6. تشغيل المشروع محلياً

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

اضبط `SECRET_KEY` وبيانات اعتماد MySQL في `.env`، ثم:

```cmd
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

افتح http://127.0.0.1:8000/ وhttp://127.0.0.1:8000/admin/.

لتشغيل مجموعة الاختبارات الآلية:

```cmd
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

## 7. حسابات العرض التجريبية

تُنشأ عبر `python manage.py seed_demo_data` (كلمة مرور حسابَي المدرّس والطالب `EduLink@2027` عبر `DEMO_PASSWORD`):

| الدور | اسم المستخدم | كلمة المرور |
| --- | --- | --- |
| المدير | `Abdullah` | كلمة مرور خاصة تُسلَّم للمهندس مباشرة (`ADMIN_PASSWORD`) ولا تُنشر في المستودع العام |
| مدرّس معتمد | `tutor_demo` | `EduLink@2027` |
| الطالب | `student_demo` | `EduLink@2027` |

لا يعيد الأمر تعيين كلمة مرور المدير الحالية عند تكراره إلا إذا مُرِّر `--admin-password` أو `ADMIN_PASSWORD`، حمايةً لبيانات الموقع العام.  
كما ينشئ الأمر 5 فئات، دورة Django منشورة بـ 3 دروس، تسجيلاً بنسبة تقدّم، مواعيد متاحة لمدة 60 يوماً قادماً (كل يومين)، حجزاً قيد الانتظار، حجزاً مكتملاً وتقييماً بـ 5 نجوم.

## 8. أمثلة على API

```cmd
curl https://Abdullah21.pythonanywhere.com/api/courses/
curl https://Abdullah21.pythonanywhere.com/api/courses/1/
```

الحصول على توكن API واستخدامه لنقاط حجوزات الطالب:

```cmd
curl -X POST https://Abdullah21.pythonanywhere.com/api/auth/token/ -d "username=student_demo&password=EduLink@2027"
curl https://Abdullah21.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN"
curl -X POST https://Abdullah21.pythonanywhere.com/api/bookings/ -H "Authorization: Token YOUR_TOKEN" -H "Content-Type: application/json" -d "{\"slot_id\":1,\"note\":\"Help with Django models\"}"
```

سلوك الواجهة ورموز الحالة مفصّلة في `docs/API.md`.

## 9. النشر

نُشر المشروع على PythonAnywhere مع SQLite على https://Abdullah21.pythonanywhere.com (`DEBUG=False` و`PRODUCTION=True`). الإرشادات التفصيلية في `deployment/README.md`، مع قالب WSGI في `deployment/pythonanywhere_wsgi.py` وقالب ملف البيئة الخاص في `deployment/.env.production.example`.
