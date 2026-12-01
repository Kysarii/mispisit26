"""Apply migrations, adopting the existing lab5 schema before startup."""

import os
import sys

import django
from django.core.management import call_command


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

call_command("migrate", interactive=False, fake_initial=True)
os.execvp(sys.argv[1], sys.argv[1:])
