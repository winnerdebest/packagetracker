from pathlib import Path
import os
import sys
import dj_database_url
from environ import Env

BASE_DIR = Path(__file__).resolve().parent.parent

env = Env()
env_file = BASE_DIR / '.env'
if env_file.exists():
    Env.read_env(env_file)

IS_RENDER = bool(os.environ.get('RENDER'))
ENVIRONMENT = env('ENVIRONMENT', default='production' if IS_RENDER else 'development')
DEBUG = ENVIRONMENT == 'development'

SECRET_KEY = env(
    'SECRET_KEY',
    default='django-insecure-cpd-local-dev-key-change-in-production' if DEBUG else '',
)
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable must be set in production.")

_base_hosts = [
    'continentalprivate.delivery',
    'www.continentalprivate.delivery',
    '.continentalprivate.delivery',
    'continental-private-delivery.onrender.com',
    '.onrender.com',
    '.ngrok-free.app',
    '.ngrok-free.dev',
    '.ngrok.io',
    'localhost',
    '127.0.0.1',
]
ALLOWED_HOSTS = list(dict.fromkeys(_base_hosts + env.list('ALLOWED_HOSTS', default=[])))

_base_csrf_origins = [
    'https://continentalprivate.delivery',
    'https://www.continentalprivate.delivery',
    'https://*.continentalprivate.delivery',
    'https://continental-private-delivery.onrender.com',
    'https://*.onrender.com',
    'https://*.ngrok-free.app',
    'https://*.ngrok-free.dev',
    'https://*.ngrok.io',
    'http://127.0.0.1:8000',
    'http://localhost:8000',
]
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(_base_csrf_origins + env.list('CSRF_TRUSTED_ORIGINS', default=[])))

# Session-based auto logout after 30 minutes of inactivity
SESSION_COOKIE_AGE = 1800
SESSION_SAVE_EVERY_REQUEST = True

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'list_packages'
LOGOUT_REDIRECT_URL = 'login'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'tracking',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'package_tracker.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'package_tracker.wsgi.application'

# Database: uses Neon PostgreSQL via DATABASE_URL when set (except during unit tests)
RUNNING_TESTS = 'test' in sys.argv
DATABASE_URL = env('DATABASE_URL', default='')
if DATABASE_URL and not RUNNING_TESTS:
    DATABASES = {
        'default': dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=60,
            conn_health_checks=True,
            ssl_require=True,
        )
    }
    # Safe with Neon PgBouncer transaction pooler (-pooler)
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Production proxy & cookie hardening (Render / Railway / Cloudflare)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    USE_X_FORWARDED_HOST = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)
    SECURE_REDIRECT_EXEMPT = [r'^health/?$']
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
