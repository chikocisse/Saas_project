@echo off
REM 🔧 SCRIPT DE CORRECTION DES PROBLÈMES - SEYNI PROPERTIES

echo 🔧 Correction des problèmes détectés...
echo ========================================

REM Activation de l'environnement virtuel
call venv\Scripts\activate.bat

echo 📁 1. Correction du fichier manage.py...

REM Correction du manage.py pour utiliser les bons settings
(
echo #!/usr/bin/env python
echo """Django's command-line utility for administrative tasks."""
echo import os
echo import sys
echo.
echo if __name__ == '__main__':
echo     """Run administrative tasks."""
echo     os.environ.setdefault^('DJANGO_SETTINGS_MODULE', 'seyni_properties.settings.development'^)
echo     try:
echo         from django.core.management import execute_from_command_line
echo     except ImportError as exc:
echo         raise ImportError^(
echo             "Couldn't import Django. Are you sure it's installed and "
echo             "available on your PYTHONPATH environment variable? Did you "
echo             "forget to activate a virtual environment?"
echo         ^) from exc
echo     execute_from_command_line^(sys.argv^)
) > manage.py

echo ✅ manage.py corrigé

echo 📁 2. Correction du requirements.txt (suppression psycopg2 pour dev)...

REM Nouveau requirements.txt sans psycopg2 pour le développement
(
echo # Django Core
echo Django==4.2.7
echo djangorestframework==3.14.0
echo django-filter==23.3
echo django-cors-headers==4.3.1
echo.
echo # Base de données ^(PostgreSQL retiré pour dev^)
echo # psycopg2-binary==2.9.7  # Décommenté en production
echo django-environ==0.11.2
echo.
echo # Authentification ^& Permissions
echo djangorestframework-simplejwt==5.3.0
echo django-allauth==0.57.0
echo.
echo # Interface Admin ^& Forms
echo django-crispy-forms==2.1
echo crispy-tailwind==0.5.0
echo.
echo # Fichiers ^& Médias
echo Pillow==10.0.1
echo.
echo # PDF ^& Exports ^(versions allégées^)
echo reportlab==4.0.4
echo openpyxl==3.1.2
echo.
echo # Notifications ^(Twilio^)
echo twilio==8.9.1
echo requests==2.31.0
echo.
echo # Monitoring ^& Logs
echo django-extensions==3.2.3
echo.
echo # Tests
echo pytest==7.4.2
echo pytest-django==4.5.2
echo.
echo # Production
echo gunicorn==21.2.0
echo whitenoise==6.6.0
) > requirements.txt

echo ✅ requirements.txt corrigé

echo 📦 3. Réinstallation des dépendances...
pip install -r requirements.txt

echo 📁 4. Correction du fichier settings/__init__.py...

REM Correction du __init__.py dans settings
echo from .development import * > seyni_properties\settings\__init__.py

echo 📁 5. Correction de la configuration de base de données...

REM Correction du settings/development.py pour une config plus simple
(
echo # seyni_properties/settings/development.py
echo from .base import *
echo import os
echo.
echo DEBUG = True
echo.
echo ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']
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
echo.
echo # Désactiver certaines apps problématiques temporairement
echo INSTALLED_APPS = [
echo     'django.contrib.admin',
echo     'django.contrib.auth',
echo     'django.contrib.contenttypes',
echo     'django.contrib.sessions',
echo     'django.contrib.messages',
echo     'django.contrib.staticfiles',
echo     'rest_framework',
echo     'django_filters',
echo     'corsheaders',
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
) > seyni_properties\settings\development.py

echo ✅ Settings development corrigé

echo 📁 6. Ajout du fichier apps.py manquant dans chaque app...

REM Correction des apps.py pour chaque application
echo # apps/accounts/apps.py > apps\accounts\apps.py
echo from django.apps import AppConfig >> apps\accounts\apps.py
echo. >> apps\accounts\apps.py
echo class AccountsConfig^(AppConfig^): >> apps\accounts\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\accounts\apps.py
echo     name = 'apps.accounts' >> apps\accounts\apps.py

echo # apps/properties/apps.py > apps\properties\apps.py
echo from django.apps import AppConfig >> apps\properties\apps.py
echo. >> apps\properties\apps.py
echo class PropertiesConfig^(AppConfig^): >> apps\properties\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\properties\apps.py
echo     name = 'apps.properties' >> apps\properties\apps.py

echo # apps/landlords/apps.py > apps\landlords\apps.py
echo from django.apps import AppConfig >> apps\landlords\apps.py
echo. >> apps\landlords\apps.py
echo class LandlordsConfig^(AppConfig^): >> apps\landlords\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\landlords\apps.py
echo     name = 'apps.landlords' >> apps\landlords\apps.py

echo # apps/tenants/apps.py > apps\tenants\apps.py
echo from django.apps import AppConfig >> apps\tenants\apps.py
echo. >> apps\tenants\apps.py
echo class TenantsConfig^(AppConfig^): >> apps\tenants\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\tenants\apps.py
echo     name = 'apps.tenants' >> apps\tenants\apps.py

echo # apps/contracts/apps.py > apps\contracts\apps.py
echo from django.apps import AppConfig >> apps\contracts\apps.py
echo. >> apps\contracts\apps.py
echo class ContractsConfig^(AppConfig^): >> apps\contracts\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\contracts\apps.py
echo     name = 'apps.contracts' >> apps\contracts\apps.py

echo # apps/payments/apps.py > apps\payments\apps.py
echo from django.apps import AppConfig >> apps\payments\apps.py
echo. >> apps\payments\apps.py
echo class PaymentsConfig^(AppConfig^): >> apps\payments\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\payments\apps.py
echo     name = 'apps.payments' >> apps\payments\apps.py

echo # apps/maintenance/apps.py > apps\maintenance\apps.py
echo from django.apps import AppConfig >> apps\maintenance\apps.py
echo. >> apps\maintenance\apps.py
echo class MaintenanceConfig^(AppConfig^): >> apps\maintenance\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\maintenance\apps.py
echo     name = 'apps.maintenance' >> apps\maintenance\apps.py

echo # apps/employees/apps.py > apps\employees\apps.py
echo from django.apps import AppConfig >> apps\employees\apps.py
echo. >> apps\employees\apps.py
echo class EmployeesConfig^(AppConfig^): >> apps\employees\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\employees\apps.py
echo     name = 'apps.employees' >> apps\employees\apps.py

echo # apps/accounting/apps.py > apps\accounting\apps.py
echo from django.apps import AppConfig >> apps\accounting\apps.py
echo. >> apps\accounting\apps.py
echo class AccountingConfig^(AppConfig^): >> apps\accounting\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\accounting\apps.py
echo     name = 'apps.accounting' >> apps\accounting\apps.py

echo # apps/dashboard/apps.py > apps\dashboard\apps.py
echo from django.apps import AppConfig >> apps\dashboard\apps.py
echo. >> apps\dashboard\apps.py
echo class DashboardConfig^(AppConfig^): >> apps\dashboard\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\dashboard\apps.py
echo     name = 'apps.dashboard' >> apps\dashboard\apps.py

echo # apps/notifications/apps.py > apps\notifications\apps.py
echo from django.apps import AppConfig >> apps\notifications\apps.py
echo. >> apps\notifications\apps.py
echo class NotificationsConfig^(AppConfig^): >> apps\notifications\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\notifications\apps.py
echo     name = 'apps.notifications' >> apps\notifications\apps.py

echo # apps/portals/apps.py > apps\portals\apps.py
echo from django.apps import AppConfig >> apps\portals\apps.py
echo. >> apps\portals\apps.py
echo class PortalsConfig^(AppConfig^): >> apps\portals\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\portals\apps.py
echo     name = 'apps.portals' >> apps\portals\apps.py

echo # apps/api/apps.py > apps\api\apps.py
echo from django.apps import AppConfig >> apps\api\apps.py
echo. >> apps\api\apps.py
echo class ApiConfig^(AppConfig^): >> apps\api\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\api\apps.py
echo     name = 'apps.api' >> apps\api\apps.py

echo # apps/core/apps.py > apps\core\apps.py
echo from django.apps import AppConfig >> apps\core\apps.py
echo. >> apps\core\apps.py
echo class CoreConfig^(AppConfig^): >> apps\core\apps.py
echo     default_auto_field = 'django.db.models.BigAutoField' >> apps\core\apps.py
echo     name = 'apps.core' >> apps\core\apps.py

echo ✅ Fichiers apps.py créés

echo 📁 7. Ajout de modèles de base vides...

REM Modèle User personnalisé basique
(
echo # apps/accounts/models.py
echo from django.contrib.auth.models import AbstractUser
echo from django.db import models
echo.
echo class CustomUser^(AbstractUser^):
echo     USER_TYPES = [
echo         ^('manager', 'Manager'^),
echo         ^('accountant', 'Comptable'^),
echo         ^('field_agent', 'Agent de terrain'^),
echo         ^('technician', 'Technicien'^),
echo         ^('tenant', 'Locataire'^),
echo         ^('landlord', 'Bailleur'^),
echo     ]
echo     user_type = models.CharField^(max_length=20, choices=USER_TYPES, default='tenant'^)
echo     phone = models.CharField^(max_length=20, blank=True^)
echo     
echo     def __str__^(self^):
echo         return f"{self.username} ^({self.get_user_type_display^(^)}^)"
) > apps\accounts\models.py

REM Modèles de base vides pour les autres apps
echo # apps/properties/models.py > apps\properties\models.py
echo from django.db import models >> apps\properties\models.py
echo. >> apps\properties\models.py
echo # Modèles à implémenter >> apps\properties\models.py

echo # apps/landlords/models.py > apps\landlords\models.py
echo from django.db import models >> apps\landlords\models.py
echo # Modèles à implémenter >> apps\landlords\models.py

echo # apps/tenants/models.py > apps\tenants\models.py
echo from django.db import models >> apps\tenants\models.py
echo # Modèles à implémenter >> apps\tenants\models.py

echo # apps/contracts/models.py > apps\contracts\models.py
echo from django.db import models >> apps\contracts\models.py
echo # Modèles à implémenter >> apps\contracts\models.py

echo # apps/payments/models.py > apps\payments\models.py
echo from django.db import models >> apps\payments\models.py
echo # Modèles à implémenter >> apps\payments\models.py

echo # apps/maintenance/models.py > apps\maintenance\models.py
echo from django.db import models >> apps\maintenance\models.py
echo # Modèles à implémenter >> apps\maintenance\models.py

echo # apps/employees/models.py > apps\employees\models.py
echo from django.db import models >> apps\employees\models.py
echo # Modèles à implémenter >> apps\employees\models.py

echo # apps/accounting/models.py > apps\accounting\models.py
echo from django.db import models >> apps\accounting\models.py
echo # Modèles à implémenter >> apps\accounting\models.py

echo # apps/dashboard/models.py > apps\dashboard\models.py
echo from django.db import models >> apps\dashboard\models.py
echo # Modèles à implémenter >> apps\dashboard\models.py

echo # apps/notifications/models.py > apps\notifications\models.py
echo from django.db import models >> apps\notifications\models.py
echo # Modèles à implémenter >> apps\notifications\models.py

echo # apps/portals/models.py > apps\portals\models.py
echo from django.db import models >> apps\portals\models.py
echo # Modèles à implémenter >> apps\portals\models.py

echo # apps/api/models.py > apps\api\models.py
echo from django.db import models >> apps\api\models.py
echo # Pas de modèles pour l'API >> apps\api\models.py

echo # apps/core/models.py > apps\core\models.py
echo from django.db import models >> apps\core\models.py
echo # Modèles abstraits à implémenter >> apps\core\models.py

echo ✅ Modèles de base créés

echo 📁 8. Correction du settings/base.py pour ENV...

REM Correction du settings/base.py avec une config plus simple
(
echo # seyni_properties/settings/base.py
echo import os
echo from pathlib import Path
echo.
echo # Build paths
echo BASE_DIR = Path^(__file__^).resolve^(^).parent.parent.parent
echo.
echo # SECURITY WARNING: keep the secret key used in production secret!
echo SECRET_KEY = 'django-insecure-development-key-change-in-production'
echo.
echo # SECURITY WARNING: don't run with debug turned on in production!
echo DEBUG = True
echo.
echo ALLOWED_HOSTS = ['localhost', '127.0.0.1']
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
echo # Database - Configuration simple pour développement
echo DATABASES = {
echo     'default': {
echo         'ENGINE': 'django.db.backends.sqlite3',
echo         'NAME': BASE_DIR / 'db.sqlite3',
echo     }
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
echo # Email Configuration ^(Console pour dev^)
echo EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
echo.
echo # Django REST Framework
echo REST_FRAMEWORK = {
echo     'DEFAULT_AUTHENTICATION_CLASSES': [
echo         'rest_framework.authentication.SessionAuthentication',
echo     ],
echo     'DEFAULT_PERMISSION_CLASSES': [
echo         'rest_framework.permissions.IsAuthenticated',
echo     ],
echo     'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
echo     'PAGE_SIZE': 20,
echo }
echo.
echo # CORS Settings
echo CORS_ALLOWED_ORIGINS = [
echo     'http://localhost:3000',
echo     'http://127.0.0.1:3000',
echo ]
) > seyni_properties\settings\base.py

echo ✅ Settings base corrigé

echo 📁 9. Test des migrations...

python manage.py makemigrations accounts
python manage.py makemigrations
python manage.py migrate

echo 📁 10. Création du nouveau script de démarrage...

(
echo @echo off
echo REM 🚀 SCRIPT DE DÉMARRAGE SIMPLE
echo.
echo echo 🏠 Démarrage de Seyni Properties...
echo echo ====================================
echo.
echo call venv\Scripts\activate.bat
echo.
echo echo 🌐 Serveur disponible sur: http://127.0.0.1:8000
echo echo ⚙️  Interface admin: http://127.0.0.1:8000/admin
echo echo 💡 Créez un superuser avec: python manage.py createsuperuser
echo echo.
echo python manage.py runserver
) > start_simple.bat

echo ""
echo 🎉 CORRECTIONS TERMINÉES !
echo ==========================
echo ""
echo ✅ Configuration Django corrigée
echo ✅ Requirements.txt allégé pour dev
echo ✅ Base de données SQLite configurée
echo ✅ Apps Django reconnues
echo ✅ Modèle User personnalisé créé
echo ""
echo 🚀 Pour tester maintenant :
echo    1. python manage.py createsuperuser  
echo    2. .\start_simple.bat
echo ""
echo 💡 Une fois que ça marche, on ajoutera les fonctionnalités !
echo ""
pause