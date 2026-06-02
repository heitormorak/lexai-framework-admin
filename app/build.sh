#!/usr/bin/env bash
# Render / Railway build script (run from app root)
set -o errexit

pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py bootstrap_shared_tables
python manage.py collectstatic --noinput
