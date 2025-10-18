"""
Django settings for hostel_booking_project project.
"""

from pathlib import Path
import os
import urllib.parse
from django.core.exceptions import ImproperlyConfigured

# Optional: allow using PyMySQL as a drop-in replacement for MySQLdb.
# This helps when using PyMySQL on hosts where mysqlclient is not installed.
try:
    import pymysql
    pymysql.install_as_MySQLdb()
except Exception:
    # If PyMySQL isn't available, we'll assume mysqlclient (MySQLdb) is installed
    pass

BASE_DIR = Path(__file__).resolve().parent.parent

# Read sensitive settings from environment variables. These fallbacks are
# intentionally conservative for local development but MUST be overridden in
# production by setting the corresponding environment variables.
# SECURITY: Keep the secret key out of source control and set DJANGO_SECRET_KEY
# in your environment for production deployments.
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'YOUR_SECRET_KEY_HERE')

# DEBUG should be explicitly set to 'False' in production environments.
DEBUG = os.getenv('DJANGO_DEBUG', 'True').lower() in ('1', 'true', 'yes')

# ALLOWED_HOSTS may be provided as a comma-separated environment variable.
# Default keeps localhost for development.
ALLOWED_HOSTS = [h.strip() for h in os.getenv('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if h.strip()]

# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'authentication',
    'hostels',
    'payments',
    'corsheaders',
    'rest_framework.authtoken',
    'djoser', # <-- We need djoser for token-based auth
    'drf_spectacular',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'hostel_booking_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'hostel_booking_project.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# If a DATABASE_URL is provided use it (recommended for production). Supported
# schemes: postgres, postgresql, postgres://, sqlite.
database_url = os.getenv('DATABASE_URL', '')
if database_url:
    parsed = urllib.parse.urlparse(database_url)
    if parsed.scheme.startswith('postgres') or parsed.scheme.startswith('postgresql'):
        # Example: postgres://user:pass@host:port/dbname
        db_name = parsed.path.lstrip('/')
        # URL-decode username/password to support special characters
        db_user = urllib.parse.unquote_plus(parsed.username) if parsed.username else None
        db_password = urllib.parse.unquote_plus(parsed.password) if parsed.password else None
        db_host = parsed.hostname
        db_port = parsed.port or ''
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': db_name,
                'USER': db_user,
                'PASSWORD': db_password,
                'HOST': db_host,
                'PORT': db_port,
                'CONN_MAX_AGE': int(os.getenv('CONN_MAX_AGE', '60')),
            }
        }
    elif parsed.scheme == 'sqlite' or database_url.endswith('.sqlite3'):
        # Allow DATABASE_URL=file:///path/to/db.sqlite3
        path = parsed.path or parsed.path
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': path,
            }
        }
    elif parsed.scheme.startswith('mysql'):
        # Example: mysql://user:pass@host:port/dbname
        db_name = parsed.path.lstrip('/')
        db_user = urllib.parse.unquote_plus(parsed.username) if parsed.username else None
        db_password = urllib.parse.unquote_plus(parsed.password) if parsed.password else None
        db_host = parsed.hostname
        db_port = parsed.port or ''
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': db_name,
                'USER': db_user,
                'PASSWORD': db_password,
                'HOST': db_host,
                'PORT': db_port,
                # Recommended options for MySQL; adjust if needed
                'OPTIONS': {
                    'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
                    'charset': 'utf8mb4',
                },
            }
        }


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Configure CORS origins. In development (DEBUG=True) we allow all origins to
# simplify running frontend on a different port (e.g. Vite on localhost:8080).
# In production, set CORS_ALLOWED_ORIGINS to a comma-separated list of
# allowed origins, or set CORS_ALLOW_ALL_ORIGINS explicitly.
cors_origins_env = os.getenv('CORS_ALLOWED_ORIGINS', '')
if cors_origins_env:
    CORS_ALLOWED_ORIGINS = [o.strip() for o in cors_origins_env.split(',') if o.strip()]
else:
    CORS_ALLOWED_ORIGINS = []

# Allow all origins during development for convenience. In production you must
# explicitly set CORS_ALLOWED_ORIGINS or CORS_ALLOW_ALL_ORIGINS via env vars.
CORS_ALLOW_ALL_ORIGINS = bool(DEBUG) or os.getenv('CORS_ALLOW_ALL_ORIGINS', 'False').lower() in ('1', 'true', 'yes')

# Custom User Model
AUTH_USER_MODEL = 'authentication.User'

# Consolidated DJOSER Settings


# Add this block to configure DRF authentication
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.TokenAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    # Use drf-spectacular's AutoSchema implementation for OpenAPI generation
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# drf-spectacular configuration (minimal). Customize as needed for your API.
SPECTACULAR_SETTINGS = {
    'TITLE': 'Hostel Booking API',
    'DESCRIPTION': 'API schema for Hostel Booking project',
    'VERSION': '1.0.0',
}


# Consolidated Email Settings


# Razorpay API Keys must be set via environment in production. Leave blank for
# local dev and set RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET in your environment
# or a secrets manager.


# Optionally override allowed hosts from env (already set above). Keep this line
# for compatibility if older local configs set ALLOWED_HOSTS below.
ALLOWED_HOSTS = ALLOWED_HOSTS

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Static files (for production use collectstatic)
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Use WhiteNoise storage for serving static files in production
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Honor X-Forwarded-Proto header for request.is_secure() when behind a proxy
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Parse CSRF_TRUSTED_ORIGINS from environment (comma-separated)
csrf_trusted = os.getenv('CSRF_TRUSTED_ORIGINS', '')
if csrf_trusted:
    CSRF_TRUSTED_ORIGINS = [o.strip() for o in csrf_trusted.split(',') if o.strip()]

# Allow credentials for CORS if needed (set via env)
CORS_ALLOW_CREDENTIALS = os.getenv('CORS_ALLOW_CREDENTIALS', 'True' if DEBUG else 'False').lower() in ('1', 'true', 'yes')



# ==========================
# Production security block
# ==========================
# When DJANGO_DEBUG is false, enable stricter security defaults. These are
# conservative defaults you should review for your environment.
if not DEBUG:
    # Redirect all HTTP to HTTPS
    SECURE_SSL_REDIRECT = True

    # HSTS: tell browsers to use HTTPS for future requests
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '63072000'))  # 2 years
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

    # Secure cookies
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    # Browser protections
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

    # Ensure secure referrer policy
    SECURE_REFERRER_POLICY = 'same-origin'

    # Tighten allowed hosts if provided explicitly
    if os.getenv('DJANGO_ALLOWED_HOSTS'):
        ALLOWED_HOSTS = [h.strip() for h in os.getenv('DJANGO_ALLOWED_HOSTS').split(',') if h.strip()]

    # Don't leak detailed error pages
    DEBUG_PROPAGATE_EXCEPTIONS = False

    # Logging: send warnings and errors to console (or wire to Sentry in production)
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
            },
        },
        'root': {
            'handlers': ['console'],
            'level': os.getenv('DJANGO_LOG_LEVEL', 'WARNING'),
        },
    }
