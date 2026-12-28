"""PythonAnywhere WSGI configuration template.

Copy the contents into your PythonAnywhere WSGI file
(/var/www/<username>_pythonanywhere_com_wsgi.py) and replace
'<your-pythonanywhere-username>' and '/home/<your-pythonanywhere-username>'.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path('/home/<your-pythonanywhere-username>/EduLink')

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / '.env')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
