#!/bin/sh
set -e

echo "Waiting for PostgreSQL..."
while ! nc -z db 5432 2>/dev/null; do
  sleep 0.1
done
echo "PostgreSQL started"

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "$DJANGO_SETTINGS_MODULE" = "sports_management.settings.development" ]; then
  python manage.py createsuperuser --noinput --email admin@example.com 2>/dev/null || true
fi

exec "$@"
