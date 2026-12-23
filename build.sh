#!/usr/bin/env bash
# Render build command: ./build.sh
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt', quiet=True); nltk.download('brown', quiet=True)" || true
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_data
