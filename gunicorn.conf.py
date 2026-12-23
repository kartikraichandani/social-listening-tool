# Picked up automatically by gunicorn from the working directory (Render rootDir).
import os

# Realtime search and the chatbot call external APIs that can take
# longer than gunicorn's 30s default, which caused HTML 500 errors.
timeout = 120
graceful_timeout = 30


def on_starting(server):
    """Make sure the database has tables and the bundled dataset before serving.

    Render's free disk is ephemeral, so the SQLite file can be fresh on every
    start. seed_data is a no-op when data already exists.
    """
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'socialrelevance.settings')
    try:
        import django
        from django.core.management import call_command
        django.setup()
        call_command('migrate', interactive=False, verbosity=0)
        call_command('seed_data')
    except Exception as exc:  # never block the server from starting
        server.log.error(f"Startup migrate/seed failed: {exc}")
