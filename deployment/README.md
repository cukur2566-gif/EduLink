# Deploying EduLink on PythonAnywhere

PythonAnywhere free accounts use SQLite, which is supported by `config/settings.py`
when `DB_ENGINE=django.db.backends.sqlite3`.

## 1. Create the web app

1. Register/sign in at https://www.pythonanywhere.com/.
2. Open **Web → Add a new web app → Manual configuration → Python 3.11+ (Django)**.
3. Note the generated domain: `<username>.pythonanywhere.com`.

## 2. Upload the source code

In a **Bash console**:

```bash
cd ~
git clone https://github.com/<your-github-username>/EduLink.git
cd EduLink
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Create the private environment file

```bash
cp deployment/.env.production.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Edit `.env` and set `SECRET_KEY` to the generated key and
`ALLOWED_HOSTS=<username>.pythonanywhere.com`. Keep `.env` private; it is
excluded by `.gitignore`.

## 4. Initialize the database and static files

```bash
cd ~/EduLink
source venv/bin/activate
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo_data
```

`seed_demo_data` creates the ready demo accounts (`Abdullah`, `tutor_demo`,
`student_demo`) with the password in `DEMO_PASSWORD` (default `EduLink@2027`),
plus categories, a published course, lessons, availability slots and a review.
It is safe to run more than once.

## 5. Configure WSGI and file mappings

In **Web → Code → WSGI configuration file**, paste the contents of
`deployment/pythonanywhere_wsgi.py` and replace `<your-pythonanywhere-username>`.

In **Web → Static files**, add:

| URL | Directory |
| --- | --- |
| `/static/` | `/home/<username>/EduLink/staticfiles` |
| `/media/` | `/home/<username>/EduLink/media` |

Set the virtualenv to `/home/<username>/EduLink/venv`.

## 6. Reload and verify

Click **Reload** and then verify:

- `https://<username>.pythonanywhere.com/` redirects to the public course catalog.
- `https://<username>.pythonanywhere.com/admin/` accepts the admin demo account.
- `https://<username>.pythonanywhere.com/api/courses/` returns published courses.
- Log in as `student_demo` and confirm favorites, bookings, chat and notifications.
- Log in as `tutor_demo` and confirm the dashboard charts, availability and bookings.
- `DEBUG` is `False` and no secret values appear in the public GitHub repository.
