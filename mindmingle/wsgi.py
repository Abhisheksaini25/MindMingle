"""WSGI config for MindMingle project."""
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mindmingle.settings')
application = get_wsgi_application()
