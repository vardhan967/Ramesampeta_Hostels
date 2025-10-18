Hostel Booking - Deploy to Render

This document lists the minimal, repeatable steps to deploy the Django backend to Render (https://render.com).

Prerequisites
- A Git repository containing this project, pushed to GitHub/GitLab/Bitbucket.
- Render account with repo access.
- (Optional) Managed Postgres addon on Render or an externally-hosted Postgres instance.

1) Recommended repo files
- `Procfile` (web start command) - already present:
  web: gunicorn hostel_booking_project.wsgi:application --workers 4 --bind 0.0.0.0:$PORT
- `requirements.txt` lists dependencies (ensure `psycopg[binary]`, `gunicorn`, `whitenoise`, `drf-spectacular` are present)
- `render.yaml` (optional) - this file can be used to create the Render service via the CLI or UI import.

2) Environment variables (set in Render's dashboard > Environment)
- DJANGO_SECRET_KEY: a long, random secret (>= 50 characters). Example (do not commit):
  DJANGO_SECRET_KEY=replace_with_a_secure_random_value
- DJANGO_DEBUG: False
- DATABASE_URL: postgres://<user>:<password>@<host>:<port>/<database>
- DJANGO_ALLOWED_HOSTS: your-service-name.onrender.com
- CSRF_TRUSTED_ORIGINS: https://your-service-name.onrender.com
- SECURE_HSTS_SECONDS: 63072000
- SECURE_SSL_REDIRECT: True
- SESSION_COOKIE_SECURE: True
- CSRF_COOKIE_SECURE: True
- RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET (if you use Razorpay in production)
- CONN_MAX_AGE: 60

3) Build & Start commands
- Build command (Render will run during deploy):
  pip install -r requirements.txt
- Start command (Render uses Procfile by default):
  gunicorn hostel_booking_project.wsgi:application --workers 4 --bind 0.0.0.0:$PORT

4) Post-deploy / one-time tasks
- Run migrations:
  python manage.py migrate
- Create or configure a superuser:
  python manage.py createsuperuser
- Collect static on the server (if not done as part of build):
  python manage.py collectstatic --noinput

5) Health checks and smoke tests
- Visit the service URL and confirm a 200 or 302 on the root:
  curl -I https://your-service-name.onrender.com
- Test API token login:
  curl -X POST https://your-service-name.onrender.com/api/auth/token/login/ -H "Content-Type: application/json" -d '{"email":"you@example.com","password":"yourpassword"}'

6) Troubleshooting tips
- If migrations fail with authentication errors, verify DATABASE_URL and test `psql` externally.
- If static files 404, ensure `collectstatic` ran and `STATICFILES_STORAGE` is set to WhiteNoise's storage.
- Check Render logs (Service > Logs) for error tracebacks.

7) Security notes
- Never commit `DJANGO_SECRET_KEY` or DB credentials.
- Rotate API keys (Razorpay) and secrets before going to production.

If you want, I can produce a `render.yaml` next with a sample web service and a managed Postgres addon configuration (placeholders). I can also produce a `postdeploy.sh` script to run migrations automatically via Render's cron or as a post-deploy hook.
