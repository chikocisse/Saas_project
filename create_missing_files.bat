@echo off
REM 🔧 SCRIPT DE CRÉATION DES FICHIERS MANQUANTS - SEYNI PROPERTIES
REM Ce script crée tous les fichiers qui ne sont pas générés automatiquement par Django

echo 🔧 Création des fichiers manquants pour Seyni Properties...
echo ===============================================================

REM 1. CRÉATION DES FICHIERS DE CONFIGURATION DJANGO

REM Settings modulaires
echo 📁 Création des fichiers de configuration...
(
echo # seyni_properties/settings/base.py
echo import os
echo from pathlib import Path
echo import environ
echo.
echo # Build paths
echo BASE_DIR = Path^(__file__^).resolve^(^).parent.parent.parent
echo.
echo # Environment variables
echo env = environ.Env^(
echo     DEBUG=^(bool, False^)
echo ^)
echo.
echo # Read .env file
echo environ.Env.read_env^(BASE_DIR / '.env'^)
echo.
echo # SECURITY WARNING: keep the secret key used in production secret!
echo SECRET_KEY = env^('SECRET_KEY'^)
echo.
echo # SECURITY WARNING: don't run with debug turned on in production!
echo DEBUG = env^('DEBUG'^)
echo.
echo ALLOWED_HOSTS = env.list^('ALLOWED_HOSTS', default=[]^)
echo.
echo # Application definition
echo DJANGO_APPS = [
echo     'django.contrib.admin',
echo     'django.contrib.auth',
echo     'django.contrib.contenttypes',
echo     'django.contrib.sessions',
echo     'django.contrib.messages',
echo     'django.contrib.staticfiles',
echo ]
echo.
echo THIRD_PARTY_APPS = [
echo     'rest_framework',
echo     'django_filters',
echo     'corsheaders',
echo     'crispy_forms',
echo     'crispy_tailwind',
echo     'import_export',
echo ]
echo.
echo LOCAL_APPS = [
echo     'apps.accounts',
echo     'apps.properties',
echo     'apps.landlords',
echo     'apps.tenants',
echo     'apps.contracts',
echo     'apps.payments',
echo     'apps.maintenance',
echo     'apps.employees',
echo     'apps.accounting',
echo     'apps.dashboard',
echo     'apps.notifications',
echo     'apps.portals',
echo     'apps.api',
echo     'apps.core',
echo ]
echo.
echo INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS
echo.
echo MIDDLEWARE = [
echo     'corsheaders.middleware.CorsMiddleware',
echo     'django.middleware.security.SecurityMiddleware',
echo     'whitenoise.middleware.WhiteNoiseMiddleware',
echo     'django.contrib.sessions.middleware.SessionMiddleware',
echo     'django.middleware.common.CommonMiddleware',
echo     'django.middleware.csrf.CsrfViewMiddleware',
echo     'django.contrib.auth.middleware.AuthenticationMiddleware',
echo     'django.contrib.messages.middleware.MessageMiddleware',
echo     'django.middleware.clickjacking.XFrameOptionsMiddleware',
echo ]
echo.
echo ROOT_URLCONF = 'seyni_properties.urls'
echo.
echo TEMPLATES = [
echo     {
echo         'BACKEND': 'django.template.backends.django.DjangoTemplates',
echo         'DIRS': [BASE_DIR / 'templates'],
echo         'APP_DIRS': True,
echo         'OPTIONS': {
echo             'context_processors': [
echo                 'django.template.context_processors.debug',
echo                 'django.template.context_processors.request',
echo                 'django.contrib.auth.context_processors.auth',
echo                 'django.contrib.messages.context_processors.messages',
echo             ],
echo         },
echo     },
echo ]
echo.
echo WSGI_APPLICATION = 'seyni_properties.wsgi.application'
echo.
echo # Database
echo DATABASES = {
echo     'default': env.db^(^)
echo }
echo.
echo # Custom User Model
echo AUTH_USER_MODEL = 'accounts.CustomUser'
echo.
echo # Password validation
echo AUTH_PASSWORD_VALIDATORS = [
echo     {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
echo     {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
echo     {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
echo     {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
echo ]
echo.
echo # Internationalization
echo LANGUAGE_CODE = 'fr-fr'
echo TIME_ZONE = 'Africa/Dakar'
echo USE_I18N = True
echo USE_TZ = True
echo.
echo # Static files
echo STATIC_URL = '/static/'
echo STATIC_ROOT = BASE_DIR / 'staticfiles'
echo STATICFILES_DIRS = [BASE_DIR / 'static']
echo.
echo # Media files
echo MEDIA_URL = '/media/'
echo MEDIA_ROOT = BASE_DIR / 'media'
echo.
echo # Default primary key field type
echo DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
echo.
echo # Email Configuration
echo EMAIL_BACKEND = env^('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend'^)
echo EMAIL_HOST = env^('EMAIL_HOST', default=''^)
echo EMAIL_PORT = env^('EMAIL_PORT', default=587^)
echo EMAIL_USE_TLS = env^('EMAIL_USE_TLS', default=True^)
echo EMAIL_HOST_USER = env^('EMAIL_HOST_USER', default=''^)
echo EMAIL_HOST_PASSWORD = env^('EMAIL_HOST_PASSWORD', default=''^)
echo DEFAULT_FROM_EMAIL = env^('DEFAULT_FROM_EMAIL', default='noreply@seyniproperties.com'^)
echo.
echo # Twilio Configuration
echo TWILIO_ACCOUNT_SID = env^('TWILIO_ACCOUNT_SID', default=''^)
echo TWILIO_AUTH_TOKEN = env^('TWILIO_AUTH_TOKEN', default=''^)
echo TWILIO_PHONE_NUMBER = env^('TWILIO_PHONE_NUMBER', default=''^)
echo TWILIO_DEBUG = env^('TWILIO_DEBUG', default=True^)
echo.
echo # Application Settings
echo FRONTEND_URL = env^('FRONTEND_URL', default='http://localhost:8000'^)
echo SUPPORT_PHONE = env^('SUPPORT_PHONE', default='+221 XX XXX XX XX'^)
echo COMPANY_NAME = env^('COMPANY_NAME', default='Seyni Properties'^)
echo.
echo # Django REST Framework
echo REST_FRAMEWORK = {
echo     'DEFAULT_AUTHENTICATION_CLASSES': [
echo         'rest_framework.authentication.SessionAuthentication',
echo         'rest_framework_simplejwt.authentication.JWTAuthentication',
echo     ],
echo     'DEFAULT_PERMISSION_CLASSES': [
echo         'rest_framework.permissions.IsAuthenticated',
echo     ],
echo     'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
echo     'PAGE_SIZE': 20,
echo }
echo.
echo # Crispy Forms
echo CRISPY_ALLOWED_TEMPLATE_PACKS = 'tailwind'
echo CRISPY_TEMPLATE_PACK = 'tailwind'
echo.
echo # CORS Settings
echo CORS_ALLOWED_ORIGINS = [
echo     'http://localhost:3000',
echo     'http://127.0.0.1:3000',
echo ]
echo.
echo # Logging
echo LOGGING = {
echo     'version': 1,
echo     'disable_existing_loggers': False,
echo     'handlers': {
echo         'file': {
echo             'level': 'INFO',
echo             'class': 'logging.FileHandler',
echo             'filename': BASE_DIR / 'logs' / 'django.log',
echo         },
echo     },
echo     'loggers': {
echo         'django': {
echo             'handlers': ['file'],
echo             'level': 'INFO',
echo             'propagate': True,
echo         },
echo     },
echo }
) > seyni_properties\settings\base.py

REM Development settings
(
echo # seyni_properties/settings/development.py
echo from .base import *
echo.
echo DEBUG = True
echo.
echo ALLOWED_HOSTS = ['localhost', '127.0.0.1']
echo.
echo # Development database ^(SQLite^)
echo DATABASES = {
echo     'default': {
echo         'ENGINE': 'django.db.backends.sqlite3',
echo         'NAME': BASE_DIR / 'db.sqlite3',
echo     }
echo }
echo.
echo # Console email backend for development
echo EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
echo.
echo # Development specific settings
echo INTERNAL_IPS = [
echo     '127.0.0.1',
echo ]
) > seyni_properties\settings\development.py

REM Production settings
(
echo # seyni_properties/settings/production.py
echo from .base import *
echo.
echo DEBUG = False
echo.
echo ALLOWED_HOSTS = env.list^('ALLOWED_HOSTS'^)
echo.
echo # Production database ^(PostgreSQL^)
echo DATABASES = {
echo     'default': env.db^(^)
echo }
echo.
echo # Security settings
echo SECURE_SSL_REDIRECT = True
echo SECURE_PROXY_SSL_HEADER = ^('HTTP_X_FORWARDED_PROTO', 'https'^)
echo SECURE_HSTS_SECONDS = 31536000
echo SECURE_HSTS_INCLUDE_SUBDOMAINS = True
echo SECURE_HSTS_PRELOAD = True
echo.
echo # Static files
echo STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
) > seyni_properties\settings\production.py

REM Testing settings
(
echo # seyni_properties/settings/testing.py
echo from .base import *
echo.
echo DEBUG = True
echo.
echo # Test database
echo DATABASES = {
echo     'default': {
echo         'ENGINE': 'django.db.backends.sqlite3',
echo         'NAME': ':memory:',
echo     }
echo }
echo.
echo # Disable migrations for faster tests
echo class DisableMigrations:
echo     def __contains__^(self, item^):
echo         return True
echo     def __getitem__^(self, item^):
echo         return None
echo.
echo MIGRATION_MODULES = DisableMigrations^(^)
echo.
echo # Password hashers for faster tests
echo PASSWORD_HASHERS = [
echo     'django.contrib.auth.hashers.MD5PasswordHasher',
echo ]
) > seyni_properties\settings\testing.py

echo ✅ Fichiers de configuration créés

REM 2. URLS PRINCIPALES
echo 📁 Création des URLs...
(
echo # seyni_properties/urls.py
echo from django.contrib import admin
echo from django.urls import path, include
echo from django.conf import settings
echo from django.conf.urls.static import static
echo.
echo urlpatterns = [
echo     path^('admin/', admin.site.urls^),
echo     path^('api/', include^('apps.api.urls'^)^),
echo     path^('accounts/', include^('apps.accounts.urls'^)^),
echo     path^('properties/', include^('apps.properties.urls'^)^),
echo     path^('tenants/', include^('apps.tenants.urls'^)^),
echo     path^('contracts/', include^('apps.contracts.urls'^)^),
echo     path^('payments/', include^('apps.payments.urls'^)^),
echo     path^('maintenance/', include^('apps.maintenance.urls'^)^),
echo     path^('notifications/', include^('apps.notifications.urls'^)^),
echo     path^('portals/', include^('apps.portals.urls'^)^),
echo     path^('', include^('apps.dashboard.urls'^)^),
echo ]
echo.
echo if settings.DEBUG:
echo     urlpatterns += static^(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT^)
echo     urlpatterns += static^(settings.STATIC_URL, document_root=settings.STATIC_ROOT^)
) > seyni_properties\urls.py

REM 3. CRÉATION DES FICHIERS POUR CHAQUE APP
echo 📁 Création des fichiers pour les apps...

REM URLs pour chaque app
echo # apps/accounts/urls.py > apps\accounts\urls.py
echo from django.urls import path >> apps\accounts\urls.py
echo from . import views >> apps\accounts\urls.py
echo. >> apps\accounts\urls.py
echo app_name = 'accounts' >> apps\accounts\urls.py
echo. >> apps\accounts\urls.py
echo urlpatterns = [ >> apps\accounts\urls.py
echo     path('login/', views.login_view, name='login'^), >> apps\accounts\urls.py
echo     path('logout/', views.logout_view, name='logout'^), >> apps\accounts\urls.py
echo     path('profile/', views.profile_view, name='profile'^), >> apps\accounts\urls.py
echo ] >> apps\accounts\urls.py

echo # apps/properties/urls.py > apps\properties\urls.py
echo from django.urls import path >> apps\properties\urls.py
echo from . import views >> apps\properties\urls.py
echo. >> apps\properties\urls.py
echo app_name = 'properties' >> apps\properties\urls.py
echo. >> apps\properties\urls.py
echo urlpatterns = [ >> apps\properties\urls.py
echo     path('', views.property_list, name='list'^), >> apps\properties\urls.py
echo     path('create/', views.property_create, name='create'^), >> apps\properties\urls.py
echo     path('^<int:pk^>/', views.property_detail, name='detail'^), >> apps\properties\urls.py
echo ] >> apps\properties\urls.py

echo # apps/tenants/urls.py > apps\tenants\urls.py
echo from django.urls import path >> apps\tenants\urls.py
echo from . import views >> apps\tenants\urls.py
echo. >> apps\tenants\urls.py
echo app_name = 'tenants' >> apps\tenants\urls.py
echo. >> apps\tenants\urls.py
echo urlpatterns = [ >> apps\tenants\urls.py
echo     path('', views.tenant_list, name='list'^), >> apps\tenants\urls.py
echo     path('create/', views.tenant_create, name='create'^), >> apps\tenants\urls.py
echo     path('^<int:pk^>/', views.tenant_detail, name='detail'^), >> apps\tenants\urls.py
echo ] >> apps\tenants\urls.py

echo # apps/contracts/urls.py > apps\contracts\urls.py
echo from django.urls import path >> apps\contracts\urls.py
echo from . import views >> apps\contracts\urls.py
echo. >> apps\contracts\urls.py
echo app_name = 'contracts' >> apps\contracts\urls.py
echo. >> apps\contracts\urls.py
echo urlpatterns = [ >> apps\contracts\urls.py
echo     path('', views.contract_list, name='list'^), >> apps\contracts\urls.py
echo     path('create/', views.contract_create, name='create'^), >> apps\contracts\urls.py
echo     path('^<int:pk^>/', views.contract_detail, name='detail'^), >> apps\contracts\urls.py
echo ] >> apps\contracts\urls.py

echo # apps/payments/urls.py > apps\payments\urls.py
echo from django.urls import path >> apps\payments\urls.py
echo from . import views >> apps\payments\urls.py
echo. >> apps\payments\urls.py
echo app_name = 'payments' >> apps\payments\urls.py
echo. >> apps\payments\urls.py
echo urlpatterns = [ >> apps\payments\urls.py
echo     path('invoices/', views.invoice_list, name='invoice_list'^), >> apps\payments\urls.py
echo     path('pay/', views.payment_form, name='payment_form'^), >> apps\payments\urls.py
echo     path('receipts/', views.receipt_list, name='receipt_list'^), >> apps\payments\urls.py
echo ] >> apps\payments\urls.py

echo # apps/maintenance/urls.py > apps\maintenance\urls.py
echo from django.urls import path >> apps\maintenance\urls.py
echo from . import views >> apps\maintenance\urls.py
echo. >> apps\maintenance\urls.py
echo app_name = 'maintenance' >> apps\maintenance\urls.py
echo. >> apps\maintenance\urls.py
echo urlpatterns = [ >> apps\maintenance\urls.py
echo     path('', views.intervention_list, name='list'^), >> apps\maintenance\urls.py
echo     path('create/', views.intervention_create, name='create'^), >> apps\maintenance\urls.py
echo     path('^<int:pk^>/', views.intervention_detail, name='detail'^), >> apps\maintenance\urls.py
echo ] >> apps\maintenance\urls.py

echo # apps/notifications/urls.py > apps\notifications\urls.py
echo from django.urls import path >> apps\notifications\urls.py
echo from . import views >> apps\notifications\urls.py
echo. >> apps\notifications\urls.py
echo app_name = 'notifications' >> apps\notifications\urls.py
echo. >> apps\notifications\urls.py
echo urlpatterns = [ >> apps\notifications\urls.py
echo     path('', views.notification_list, name='list'^), >> apps\notifications\urls.py
echo     path('templates/', views.template_manage, name='templates'^), >> apps\notifications\urls.py
echo     path('export-whatsapp/', views.export_whatsapp, name='export_whatsapp'^), >> apps\notifications\urls.py
echo ] >> apps\notifications\urls.py

echo # apps/portals/urls.py > apps\portals\urls.py
echo from django.urls import path, include >> apps\portals\urls.py
echo from . import views >> apps\portals\urls.py
echo. >> apps\portals\urls.py
echo app_name = 'portals' >> apps\portals\urls.py
echo. >> apps\portals\urls.py
echo urlpatterns = [ >> apps\portals\urls.py
echo     path('tenant/', include^('apps.portals.tenant_urls'^)^), >> apps\portals\urls.py
echo     path('landlord/', include^('apps.portals.landlord_urls'^)^), >> apps\portals\urls.py
echo     path('employee/', include^('apps.portals.employee_urls'^)^), >> apps\portals\urls.py
echo ] >> apps\portals\urls.py

echo # apps/dashboard/urls.py > apps\dashboard\urls.py
echo from django.urls import path >> apps\dashboard\urls.py
echo from . import views >> apps\dashboard\urls.py
echo. >> apps\dashboard\urls.py
echo app_name = 'dashboard' >> apps\dashboard\urls.py
echo. >> apps\dashboard\urls.py
echo urlpatterns = [ >> apps\dashboard\urls.py
echo     path('', views.dashboard_home, name='home'^), >> apps\dashboard\urls.py
echo     path('stats/', views.dashboard_stats, name='stats'^), >> apps\dashboard\urls.py
echo ] >> apps\dashboard\urls.py

echo # apps/api/urls.py > apps\api\urls.py
echo from django.urls import path, include >> apps\api\urls.py
echo. >> apps\api\urls.py
echo app_name = 'api' >> apps\api\urls.py
echo. >> apps\api\urls.py
echo urlpatterns = [ >> apps\api\urls.py
echo     path('v1/', include^('apps.api.v1.urls'^)^), >> apps\api\urls.py
echo ] >> apps\api\urls.py

echo # apps/api/v1/urls.py > apps\api\v1\urls.py
echo from django.urls import path >> apps\api\v1\urls.py
echo from . import views >> apps\api\v1\urls.py
echo. >> apps\api\v1\urls.py
echo urlpatterns = [ >> apps\api\v1\urls.py
echo     path('properties/', views.PropertyListAPIView.as_view^(^), name='property-list'^), >> apps\api\v1\urls.py
echo     path('tenants/', views.TenantListAPIView.as_view^(^), name='tenant-list'^), >> apps\api\v1\urls.py
echo ] >> apps\api\v1\urls.py

REM 4. CRÉATION DES FICHIERS UTILS ET SERVICES
echo 📁 Création des fichiers utilitaires...

REM Fichiers utils de base
echo # apps/core/utils.py > apps\core\utils.py
echo """Utilitaires communs pour le projet""" >> apps\core\utils.py
echo import string >> apps\core\utils.py
echo import random >> apps\core\utils.py
echo from datetime import datetime >> apps\core\utils.py
echo. >> apps\core\utils.py
echo def generate_reference^(prefix='REF', length=6^): >> apps\core\utils.py
echo     """Génère une référence unique""" >> apps\core\utils.py
echo     random_str = ''.join^(random.choices^(string.ascii_uppercase + string.digits, k=length^)^) >> apps\core\utils.py
echo     return f"{prefix}-{datetime.now^(^).year}-{random_str}" >> apps\core\utils.py

echo # apps/properties/utils.py > apps\properties\utils.py
echo """Utilitaires pour les biens immobiliers""" >> apps\properties\utils.py
echo from apps.core.utils import generate_reference >> apps\properties\utils.py
echo. >> apps\properties\utils.py
echo def generate_property_reference^(^): >> apps\properties\utils.py
echo     """Génère une référence pour un bien""" >> apps\properties\utils.py
echo     return generate_reference^('PROP'^) >> apps\properties\utils.py

echo # apps/contracts/utils.py > apps\contracts\utils.py
echo """Utilitaires pour les contrats""" >> apps\contracts\utils.py
echo from apps.core.utils import generate_reference >> apps\contracts\utils.py
echo. >> apps\contracts\utils.py
echo def generate_contract_reference^(^): >> apps\contracts\utils.py
echo     """Génère une référence pour un contrat""" >> apps\contracts\utils.py
echo     return generate_reference^('CTR'^) >> apps\contracts\utils.py

echo # apps/payments/utils.py > apps\payments\utils.py
echo """Utilitaires pour les paiements""" >> apps\payments\utils.py
echo from apps.core.utils import generate_reference >> apps\payments\utils.py
echo. >> apps\payments\utils.py
echo def generate_invoice_reference^(^): >> apps\payments\utils.py
echo     """Génère une référence pour une facture""" >> apps\payments\utils.py
echo     return generate_reference^('FAC'^) >> apps\payments\utils.py

echo # apps/notifications/utils.py > apps\notifications\utils.py
echo """Utilitaires pour les notifications""" >> apps\notifications\utils.py
echo import re >> apps\notifications\utils.py
echo. >> apps\notifications\utils.py
echo def format_phone_number^(phone^): >> apps\notifications\utils.py
echo     """Formate un numéro de téléphone""" >> apps\notifications\utils.py
echo     # Supprime tous les caractères non numériques >> apps\notifications\utils.py
echo     phone = re.sub^(r'[^0-9]', '', phone^) >> apps\notifications\utils.py
echo     return phone >> apps\notifications\utils.py

REM 5. CRÉATION DES SERVICES
echo 📁 Création des services...

echo # apps/notifications/services.py > apps\notifications\services.py
echo """Service de notifications Twilio""" >> apps\notifications\services.py
echo from django.conf import settings >> apps\notifications\services.py
echo from twilio.rest import Client >> apps\notifications\services.py
echo import logging >> apps\notifications\services.py
echo. >> apps\notifications\services.py
echo logger = logging.getLogger^(__name__^) >> apps\notifications\services.py
echo. >> apps\notifications\services.py
echo class TwilioService: >> apps\notifications\services.py
echo     def __init__^(self^): >> apps\notifications\services.py
echo         self.client = Client^( >> apps\notifications\services.py
echo             settings.TWILIO_ACCOUNT_SID, >> apps\notifications\services.py
echo             settings.TWILIO_AUTH_TOKEN >> apps\notifications\services.py
echo         ^) >> apps\notifications\services.py
echo. >> apps\notifications\services.py
echo     def send_sms^(self, to, message^): >> apps\notifications\services.py
echo         """Envoie un SMS via Twilio""" >> apps\notifications\services.py
echo         try: >> apps\notifications\services.py
echo             message = self.client.messages.create^( >> apps\notifications\services.py
echo                 body=message, >> apps\notifications\services.py
echo                 from_=settings.TWILIO_PHONE_NUMBER, >> apps\notifications\services.py
echo                 to=to >> apps\notifications\services.py
echo             ^) >> apps\notifications\services.py
echo             return message.sid >> apps\notifications\services.py
echo         except Exception as e: >> apps\notifications\services.py
echo             logger.error^(f"Erreur envoi SMS: {e}"^) >> apps\notifications\services.py
echo             return None >> apps\notifications\services.py

REM 6. CRÉATION DES TEMPLATES DE BASE
echo 📁 Création des templates de base...

REM Template de base
(
echo ^<!DOCTYPE html^>
echo ^<html lang="fr"^>
echo ^<head^>
echo     ^<meta charset="UTF-8"^>
echo     ^<meta name="viewport" content="width=device-width, initial-scale=1.0"^>
echo     ^<title^>{% block title %}Seyni Properties{% endblock %}^</title^>
echo     ^<script src="https://cdn.tailwindcss.com"^>^</script^>
echo     ^<script src="https://unpkg.com/htmx.org@1.9.6"^>^</script^>
echo     ^<script src="https://unpkg.com/alpinejs@3.x.x/dist/cdn.min.js" defer^>^</script^>
echo ^</head^>
echo ^<body class="bg-gray-100"^>
echo     ^<nav class="bg-blue-600 text-white p-4"^>
echo         ^<div class="container mx-auto flex justify-between items-center"^>
echo             ^<h1 class="text-xl font-bold"^>Seyni Properties^</h1^>
echo             ^<div^>
echo                 {% if user.is_authenticated %}
echo                     ^<span^>Bonjour, {{ user.first_name }}^</span^>
echo                     ^<a href="{% url 'accounts:logout' %}" class="ml-4 bg-red-500 px-3 py-1 rounded"^>Déconnexion^</a^>
echo                 {% else %}
echo                     ^<a href="{% url 'accounts:login' %}" class="bg-green-500 px-3 py-1 rounded"^>Connexion^</a^>
echo                 {% endif %}
echo             ^</div^>
echo         ^</div^>
echo     ^</nav^>
echo.
echo     ^<main class="container mx-auto mt-8 px-4"^>
echo         {% block content %}
echo         {% endblock %}
echo     ^</main^>
echo ^</body^>
echo ^</html^>
) > templates\base.html

REM Template de login
(
echo {% extends 'base.html' %}
echo.
echo {% block title %}Connexion - Seyni Properties{% endblock %}
echo.
echo {% block content %}
echo ^<div class="max-w-md mx-auto bg-white p-6 rounded-lg shadow"^>
echo     ^<h2 class="text-2xl font-bold mb-4"^>Connexion^</h2^>
echo     ^<form method="post"^>
echo         {% csrf_token %}
echo         ^<div class="mb-4"^>
echo             ^<label class="block text-gray-700 text-sm font-bold mb-2"^>
echo                 Nom d'utilisateur
echo             ^</label^>
echo             ^<input type="text" name="username" class="w-full px-3 py-2 border rounded" required^>
echo         ^</div^>
echo         ^<div class="mb-6"^>
echo             ^<label class="block text-gray-700 text-sm font-bold mb-2"^>
echo                 Mot de passe
echo             ^</label^>
echo             ^<input type="password" name="password" class="w-full px-3 py-2 border rounded" required^>
echo         ^</div^>
echo         ^<button type="submit" class="w-full bg-blue-500 text-white py-2 px-4 rounded hover:bg-blue-600"^>
echo             Se connecter
echo         ^</button^>
echo     ^</form^>
echo ^</div^>
echo {% endblock %}
) > templates\auth\login.html

REM Template dashboard
(
echo {% extends 'base.html' %}
echo.
echo {% block title %}Tableau de bord - Seyni Properties{% endblock %}
echo.
echo {% block content %}
echo ^<div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8"^>
echo     ^<div class="bg-white p-6 rounded-lg shadow"^>
echo         ^<h3 class="text-lg font-semibold text-gray-700"^>Biens^</h3^>
echo         ^<p class="text-3xl font-bold text-blue-600"^>{{ total_properties }}^</p^>
echo     ^</div^>
echo     ^<div class="bg-white p-6 rounded-lg shadow"^>
echo         ^<h3 class="text-lg font-semibold text-gray-700"^>Locataires^</h3^>
echo         ^<p class="text-3xl font-bold text-green-600"^>{{ total_tenants }}^</p^>
echo     ^</div^>
echo     ^<div class="bg-white p-6 rounded-lg shadow"^>
echo         ^<h3 class="text-lg font-semibold text-gray-700"^>Contrats^</h3^>
echo         ^<p class="text-3xl font-bold text-yellow-600"^>{{ total_contracts }}^</p^>
echo     ^</div^>
echo     ^<div class="bg-white p-6 rounded-lg shadow"^>
echo         ^<h3 class="text-lg font-semibold text-gray-700"^>Interventions^</h3^>
echo         ^<p class="text-3xl font-bold text-red-600"^>{{ pending_interventions }}^</p^>
echo     ^</div^>
echo ^</div^>
echo.
echo ^<div class="grid grid-cols-1 lg:grid-cols-2 gap-6"^>
echo     ^<div class="bg-white p-6 rounded-lg shadow"^>
echo         ^<h3 class="text-xl font-semibold mb-4"^>Paiements récents^</h3^>
echo         ^<div class="space-y-2"^>
echo             {% for payment in recent_payments %}
echo             ^<div class="flex justify-between items-center border-b pb-2"^>
echo                 ^<span^>{{ payment.tenant_name }}^</span^>
echo                 ^<span class="font-semibold"^>{{ payment.amount }} FCFA^</span^>
echo             ^</div^>
echo             {% endfor %}
echo         ^</div^>
echo     ^</div^>
echo     ^<div class="bg-white p-6 rounded-lg shadow"^>
echo         ^<h3 class="text-xl font-semibold mb-4"^>Interventions en attente^</h3^>
echo         ^<div class="space-y-2"^>
echo             {% for intervention in pending_interventions_list %}
echo             ^<div class="flex justify-between items-center border-b pb-2"^>
echo                 ^<span^>{{ intervention.title }}^</span^>
echo                 ^<span class="text-sm text-gray-500"^>{{ intervention.property_name }}^</span^>
echo             ^</div^>
echo             {% endfor %}
echo         ^</div^>
echo     ^</div^>
echo ^</div^>
echo {% endblock %}
) > templates\dashboard\index.html

REM 7. CRÉATION DES COMMANDES DE MANAGEMENT
echo 📁 Création des commandes de management...

REM Commande pour envoyer les notifications en attente
(
echo # apps/notifications/management/commands/send_pending_notifications.py
echo from django.core.management.base import BaseCommand
echo from django.utils import timezone
echo from apps.notifications.models import Notification
echo from apps.notifications.services import TwilioService
echo.
echo class Command^(BaseCommand^):
echo     help = 'Envoie toutes les notifications en attente'
echo.
echo     def handle^(self, *args, **options^):
echo         notifications = Notification.objects.filter^(
echo             statut='en_attente',
echo             date_programmee__lte=timezone.now^(^)
echo         ^).select_related^('destinataire'^)
echo.
echo         twilio_service = TwilioService^(^)
echo         success_count = 0
echo.
echo         for notification in notifications:
echo             if notification.canal == 'sms':
echo                 result = twilio_service.send_sms^(
echo                     notification.telephone,
echo                     notification.message
echo                 ^)
echo                 if result:
echo                     notification.statut = 'envoye'
echo                     notification.date_envoi = timezone.now^(^)
echo                     notification.response_id = result
echo                     success_count += 1
echo                 else:
echo                     notification.statut = 'echec'
echo                     notification.tentatives += 1
echo.
echo                 notification.save^(^)
echo.
echo         self.stdout.write^(
echo             self.style.SUCCESS^(
echo                 f'✅ {success_count}/{notifications.count^(^)} notifications envoyées'
echo             ^)
echo         ^)
) > apps\notifications\management\commands\send_pending_notifications.py

REM Commande pour les rappels quotidiens
(
echo # apps/notifications/management/commands/daily_reminders.py
echo from django.core.management.base import BaseCommand
echo from django.utils import timezone
echo from datetime import timedelta
echo from apps.payments.models import Invoice
echo from apps.notifications.models import Notification
echo.
echo class Command^(BaseCommand^):
echo     help = 'Envoie les rappels de paiement quotidiens'
echo.
echo     def handle^(self, *args, **options^):
echo         today = timezone.now^(^).date^(^)
echo         
echo         # Factures qui arrivent à échéance dans 3 jours
echo         upcoming_due = today + timedelta^(days=3^)
echo         invoices_reminder = Invoice.objects.filter^(
echo             statut='emise',
echo             date_echeance=upcoming_due
echo         ^).select_related^('contrat__locataire__user'^)
echo.
echo         # Factures en retard
echo         overdue_invoices = Invoice.objects.filter^(
echo             statut='emise',
echo             date_echeance__lt=today
echo         ^).select_related^('contrat__locataire__user'^)
echo.
echo         reminder_count = 0
echo         overdue_count = 0
echo.
echo         # Créer les notifications de rappel
echo         for invoice in invoices_reminder:
echo             message = f"Rappel: Votre loyer de {invoice.montant_ttc} FCFA arrive à échéance le {invoice.date_echeance.strftime^('%d/%m/%Y'^)}."
echo             
echo             Notification.objects.create^(
echo                 destinataire=invoice.contrat.locataire.user,
echo                 type_notification='payment_reminder',
echo                 canal='sms',
echo                 telephone=invoice.contrat.locataire.user.phone,
echo                 message=message,
echo                 date_programmee=timezone.now^(^)
echo             ^)
echo             reminder_count += 1
echo.
echo         # Créer les notifications de retard
echo         for invoice in overdue_invoices:
echo             jours_retard = ^(today - invoice.date_echeance^).days
echo             message = f"⚠️ RETARD: Votre loyer de {invoice.montant_ttc} FCFA est en retard de {jours_retard} jours. Merci de régulariser."
echo             
echo             Notification.objects.create^(
echo                 destinataire=invoice.contrat.locataire.user,
echo                 type_notification='payment_overdue',
echo                 canal='sms',
echo                 telephone=invoice.contrat.locataire.user.phone,
echo                 message=message,
echo                 date_programmee=timezone.now^(^)
echo             ^)
echo             overdue_count += 1
echo.
echo         self.stdout.write^(
echo             self.style.SUCCESS^(
echo                 f'✅ {reminder_count} rappels et {overdue_count} alertes de retard créés'
echo             ^)
echo         ^)
) > apps\notifications\management\commands\daily_reminders.py

REM Commande pour créer les templates par défaut
(
echo # apps/notifications/management/commands/create_default_templates.py
echo from django.core.management.base import BaseCommand
echo from apps.notifications.models import MessageTemplate
echo.
echo class Command^(BaseCommand^):
echo     help = 'Crée les templates de messages par défaut'
echo.
echo     def handle^(self, *args, **options^):
echo         templates = [
echo             {
echo                 'code': 'WELCOME_TENANT_SMS',
echo                 'nom': 'Bienvenue Locataire SMS',
echo                 'type_notification': 'welcome_tenant',
echo                 'canal': 'sms',
echo                 'message_template': 'Bienvenue chez Seyni Properties ! Login: {{username}}, Mot de passe: {{password}}. Portail: {{url_portail}}'
echo             },
echo             {
echo                 'code': 'PAYMENT_REMINDER_SMS',
echo                 'nom': 'Rappel Paiement SMS',
echo                 'type_notification': 'payment_reminder',
echo                 'canal': 'sms',
echo                 'message_template': 'Rappel: Votre loyer de {{montant}} FCFA arrive à échéance le {{date_echeance}}. Bien: {{bien_nom}}'
echo             },
echo             {
echo                 'code': 'WELCOME_TENANT_EMAIL',
echo                 'nom': 'Bienvenue Locataire Email',
echo                 'type_notification': 'welcome_tenant',
echo                 'canal': 'email',
echo                 'sujet_template': 'Bienvenue chez Seyni Properties',
echo                 'message_template': '''Bonjour {{prenom}},
echo.
echo Bienvenue chez Seyni Properties !
echo.
echo Vos identifiants:
echo Login: {{username}}
echo Mot de passe: {{password}}
echo.
echo Portail: {{url_portail}}
echo.
echo Cordialement,
echo L'équipe Seyni Properties'''
echo             }
echo         ]
echo.
echo         created_count = 0
echo         for template_data in templates:
echo             template, created = MessageTemplate.objects.get_or_create^(
echo                 code=template_data['code'],
echo                 defaults=template_data
echo             ^)
echo             if created:
echo                 created_count += 1
echo.
echo         self.stdout.write^(
echo             self.style.SUCCESS^(
echo                 f'✅ {created_count} templates créés'
echo             ^)
echo         ^)
) > apps\notifications\management\commands\create_default_templates.py

REM 8. CRÉATION DES FICHIERS DE PERMISSIONS ET DECORATEURS
echo 📁 Création des fichiers de permissions...

echo # apps/core/permissions.py > apps\core\permissions.py
echo """Permissions personnalisées""" >> apps\core\permissions.py
echo from django.contrib.auth.decorators import user_passes_test >> apps\core\permissions.py
echo from django.core.exceptions import PermissionDenied >> apps\core\permissions.py
echo. >> apps\core\permissions.py
echo def is_manager^(user^): >> apps\core\permissions.py
echo     return user.is_authenticated and user.user_type == 'manager' >> apps\core\permissions.py
echo. >> apps\core\permissions.py
echo def is_accountant^(user^): >> apps\core\permissions.py
echo     return user.is_authenticated and user.user_type == 'accountant' >> apps\core\permissions.py
echo. >> apps\core\permissions.py
echo def is_tenant^(user^): >> apps\core\permissions.py
echo     return user.is_authenticated and user.user_type == 'tenant' >> apps\core\permissions.py
echo. >> apps\core\permissions.py
echo def manager_required^(view_func^): >> apps\core\permissions.py
echo     return user_passes_test^(is_manager^)^(view_func^) >> apps\core\permissions.py

echo # apps/core/decorators.py > apps\core\decorators.py
echo """Décorateurs personnalisés""" >> apps\core\decorators.py
echo from functools import wraps >> apps\core\decorators.py
echo from django.http import HttpResponseForbidden >> apps\core\decorators.py
echo from django.contrib.auth.decorators import login_required >> apps\core\decorators.py
echo. >> apps\core\decorators.py
echo def user_type_required^(*allowed_types^): >> apps\core\decorators.py
echo     def decorator^(view_func^): >> apps\core\decorators.py
echo         @wraps^(view_func^) >> apps\core\decorators.py
echo         @login_required >> apps\core\decorators.py
echo         def _wrapped_view^(request, *args, **kwargs^): >> apps\core\decorators.py
echo             if request.user.user_type not in allowed_types: >> apps\core\decorators.py
echo                 return HttpResponseForbidden^("Accès non autorisé"^) >> apps\core\decorators.py
echo             return view_func^(request, *args, **kwargs^) >> apps\core\decorators.py
echo         return _wrapped_view >> apps\core\decorators.py
echo     return decorator >> apps\core\decorators.py

REM 9. CRÉATION D'UN SCRIPT DE DÉMARRAGE RAPIDE
echo 📁 Création du script de démarrage...

(
echo @echo off
echo REM 🚀 SCRIPT DE DÉMARRAGE RAPIDE - SEYNI PROPERTIES
echo.
echo echo 🏠 Démarrage de Seyni Properties...
echo echo ====================================
echo.
echo REM Activation de l'environnement virtuel
echo call venv\Scripts\activate.bat
echo.
echo REM Migrations
echo echo 📊 Application des migrations...
echo python manage.py makemigrations
echo python manage.py migrate
echo.
echo REM Création des templates par défaut
echo echo 📝 Création des templates de notifications...
echo python manage.py create_default_templates
echo.
echo REM Collecte des fichiers statiques
echo echo 📁 Collecte des fichiers statiques...
echo python manage.py collectstatic --noinput
echo.
echo REM Démarrage du serveur
echo echo 🚀 Démarrage du serveur de développement...
echo echo.
echo echo 🌐 Serveur disponible sur: http://127.0.0.1:8000
echo echo ⚙️  Interface admin: http://127.0.0.1:8000/admin
echo echo.
echo python manage.py runserver
) > start_dev.bat

REM 10. CRÉATION DU FICHIER DE VARIABLES D'ENVIRONNEMENT COMPLET
echo 📁 Mise à jour du fichier .env...

(
echo # ==========================================
echo # CONFIGURATION SEYNI PROPERTIES
echo # ==========================================
echo.
echo # Django Core Settings
echo DEBUG=True
echo SECRET_KEY=django-insecure-change-this-in-production-seyni-properties-2025
echo ALLOWED_HOSTS=localhost,127.0.0.1
echo.
echo # Database Configuration
echo # Pour le développement ^(SQLite^)
echo DATABASE_URL=sqlite:///db.sqlite3
echo # Pour la production ^(PostgreSQL^)
echo # DATABASE_URL=postgresql://user:password@localhost:5432/seyni_properties
echo.
echo # Email Configuration
echo EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
echo EMAIL_HOST=smtp.gmail.com
echo EMAIL_PORT=587
echo EMAIL_USE_TLS=True
echo EMAIL_HOST_USER=votre-email@gmail.com
echo EMAIL_HOST_PASSWORD=votre-mot-de-passe-app
echo DEFAULT_FROM_EMAIL=Seyni Properties ^<noreply@seyniproperties.com^>
echo.
echo # Twilio Configuration ^(SMS/WhatsApp^)
echo TWILIO_ACCOUNT_SID=votre_account_sid_twilio
echo TWILIO_AUTH_TOKEN=votre_auth_token_twilio
echo TWILIO_PHONE_NUMBER=+1234567890
echo TWILIO_DEBUG=True
echo.
echo # Application URLs
echo FRONTEND_URL=http://localhost:8000
echo SUPPORT_PHONE=+221 XX XXX XX XX
echo COMPANY_NAME=Seyni Properties
echo.
echo # File Storage
echo MEDIA_URL=/media/
echo STATIC_URL=/static/
echo.
echo # Redis ^(Cache - Optionnel^)
echo REDIS_URL=redis://localhost:6379/0
echo.
echo # Sentry ^(Monitoring - Optionnel^)
echo SENTRY_DSN=
echo.
echo # AWS S3 ^(Stockage Cloud - Optionnel^)
echo AWS_ACCESS_KEY_ID=
echo AWS_SECRET_ACCESS_KEY=
echo AWS_STORAGE_BUCKET_NAME=seyni-properties-media
echo AWS_S3_REGION_NAME=eu-west-1
echo.
echo # Environnement
echo DJANGO_SETTINGS_MODULE=seyni_properties.settings.development
) > .env

echo ✅ Fichier .env mis à jour

REM 11. CRÉATION DU SCRIPT DE CONFIGURATION INITIALE
echo 📁 Création du script de configuration initiale...

(
echo @echo off
echo REM 🔧 SCRIPT DE CONFIGURATION INITIALE
echo.
echo echo 🔧 Configuration initiale de Seyni Properties...
echo echo ==============================================
echo.
echo REM Activation de l'environnement virtuel
echo call venv\Scripts\activate.bat
echo.
echo REM Installation des dépendances si nécessaire
echo echo 📦 Vérification des dépendances...
echo pip install -r requirements.txt
echo.
echo REM Création des migrations
echo echo 📊 Création des migrations...
echo python manage.py makemigrations accounts
echo python manage.py makemigrations properties
echo python manage.py makemigrations landlords
echo python manage.py makemigrations tenants
echo python manage.py makemigrations contracts
echo python manage.py makemigrations payments
echo python manage.py makemigrations maintenance
echo python manage.py makemigrations employees
echo python manage.py makemigrations accounting
echo python manage.py makemigrations dashboard
echo python manage.py makemigrations notifications
echo python manage.py makemigrations portals
echo python manage.py makemigrations core
echo.
echo REM Application des migrations
echo echo 📋 Application des migrations...
echo python manage.py migrate
echo.
echo REM Création des templates de notifications
echo echo 📝 Création des templates de notifications...
echo python manage.py create_default_templates
echo.
echo REM Collecte des fichiers statiques
echo echo 📁 Collecte des fichiers statiques...
echo python manage.py collectstatic --noinput
echo.
echo echo ✅ Configuration terminée !
echo echo.
echo echo 💡 Prochaines étapes:
echo echo    1. Créer un superutilisateur: python manage.py createsuperuser
echo echo    2. Configurer vos clés Twilio dans le fichier .env
echo echo    3. Démarrer le serveur: start_dev.bat
echo echo.
echo pause
) > setup_initial.bat

echo ""
echo 🎉 CRÉATION DES FICHIERS TERMINÉE !
echo ====================================
echo ""
echo 📁 Tous les fichiers manquants ont été créés
echo ⚙️  Configuration Django prête
echo 📱 Services de notifications configurés
echo 🎨 Templates de base créés
echo 📋 Commandes de management prêtes
echo ""
echo 💡 Prochaines étapes :
echo    1. Exécutez : setup_initial.bat
echo    2. Créez un superutilisateur
echo    3. Démarrez avec : start_dev.bat
echo ""
echo ✅ Projet Seyni Properties prêt pour le développement !
echo ""
pause