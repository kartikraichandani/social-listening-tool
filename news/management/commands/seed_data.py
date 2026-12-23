"""
Load the bundled dataset (backup_sqlite.json) into an empty database.

Safe to run on every deploy: it does nothing if news articles already exist.
Usage: python manage.py seed_data [--force]
"""
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from news.models import NewsArticle


class Command(BaseCommand):
    help = "Seed the database from backup_sqlite.json if it is empty"

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Load even if data exists')

    def handle(self, *args, **options):
        fixture = Path(settings.BASE_DIR) / 'backup_sqlite.json'
        if not fixture.exists():
            self.stdout.write(self.style.WARNING(f"No fixture at {fixture}; skipping seed"))
            return
        if NewsArticle.objects.exists() and not options['force']:
            self.stdout.write("Database already has data; skipping seed")
            return
        call_command('loaddata', str(fixture), verbosity=1)
        self.stdout.write(self.style.SUCCESS("Seed data loaded"))
