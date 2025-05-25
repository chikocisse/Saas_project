# seyni_properties/settings/development.py
from .base import *
import os

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# Development database (SQLite)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Console email backend for development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Development specific settings
INTERNAL_IPS = [
    '127.0.0.1',
]

# Désactiver certaines apps problématiques temporairement
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'django_filters',
    'corsheaders',
    'apps.accounts',
    'apps.properties',
    'apps.landlords',
    'apps.tenants',
    'apps.contracts',
    'apps.payments',
    'apps.maintenance',
    'apps.employees',
    'apps.accounting',
    'apps.dashboard',
    'apps.notifications',
    'apps.portals',
    'apps.api',
    'apps.core',
]
