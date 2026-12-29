# نشر EduLink على PythonAnywhere

تستخدم الحسابات المجانية على PythonAnywhere قاعدة بيانات SQLite، وهي مدعومة في `config/settings.py` عند ضبط `DB_ENGINE=django.db.backends.sqlite3`.

## 1. إنشاء تطبيق الويب

1. سجّل حساباً أو سجّل الدخول على https://www.pythonanywhere.com/.
2. افتح **Web → Add a new web app → Manual configuration → Python 3.11+ (Django)**.
3. دوّن النطاق المُنشأ: `<username>.pythonanywhere.com`.

## 2. رفع ملفات المشروع

في **وحدة تحكّم Bash**:

```bash
cd ~
git clone https://github.com/<your-github-username>/EduLink.git
cd EduLink
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 3. إنشاء ملف البيئة الخاص

```bash
cp deployment/.env.production.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

عدّل `.env` وضع المفتاح المولّد في `SECRET_KEY` واضبط `ALLOWED_HOSTS=<username>.pythonanywhere.com`. حافظ على خصوصية `.env`؛ وهو مستثنى عبر `.gitignore`.

## 4. تهيئة قاعدة البيانات والملفات الثابتة

```bash
cd ~/EduLink
source venv/bin/activate
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo_data
```

يُنشئ `seed_demo_data` حسابات العرض الجاهزة (`Abdullah` و`tutor_demo` و`student_demo`) بكلمة المرور الموجودة في `DEMO_PASSWORD` (الافتراضية `EduLink@2027`) لحسابَي المدرّس والطالب، ويمكن ضبط كلمة مرور خاصة للمدير عبر `ADMIN_PASSWORD` في `.env` دون نشرها في المستودع؛ ولا يعيد الأمر تعيين كلمة مرور مدير موجود عند تكراره ما لم يُمرَّر `--admin-password`. ويُنشئ الأمر أيضاً مواعيد متاحة لمدة 60 يوماً قادماً (كل يومين). الأمر آمن عند تكراره.

## 5. ضبط WSGI وربط المجلدات

في **Web → Code → WSGI configuration file**، الصق محتوى `deployment/pythonanywhere_wsgi.py` واستبدل `<your-pythonanywhere-username>` باسم مستخدمك.

في **Web → Static files**، أضف:

| الرابط | المجلد |
| --- | --- |
| `/static/` | `/home/<username>/EduLink/staticfiles` |
| `/media/` | `/home/<username>/EduLink/media` |

اضبط البيئة الافتراضية (virtualenv) على `/home/<username>/EduLink/venv`.

## 6. إعادة التحميل والتحقق

اضغط **Reload** ثم تحقّق من الآتي:

- `https://<username>.pythonanywhere.com/` يُحوّل إلى كتالوج الدورات العام.
- `https://<username>.pythonanywhere.com/admin/` يقبل حساب المدير التجريبي.
- `https://<username>.pythonanywhere.com/api/courses/` يُعيد الدورات المنشورة.
- سجّل الدخول كـ `student_demo` وتحقّق من المفضلة والحجوزات والمحادثة والإشعارات.
- سجّل الدخول كـ `tutor_demo` وتحقّق من الرسوم البيانية في لوحة التحكم والمواعيد والحجوزات.
- أن `DEBUG` يساوي `False` وأنه لا تظهر أي قيم أسرار في مستودع GitHub العام.
