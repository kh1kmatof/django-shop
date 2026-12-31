"""Runs once per Vercel deploy, after the dependencies are installed."""
import os

import django
from django.core.management import call_command

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

call_command('migrate', interactive=False)
call_command('seed_shop', if_empty=True)

# Creates the first administrator when both variables are set in Vercel.
username = os.getenv('DJANGO_SUPERUSER_USERNAME')
if username and os.getenv('DJANGO_SUPERUSER_PASSWORD'):
    from django.contrib.auth.models import User

    if not User.objects.filter(username=username).exists():
        call_command('createsuperuser', interactive=False, username=username,
                     email=os.getenv('DJANGO_SUPERUSER_EMAIL', ''))
