@echo off
REM 🚀 SCRIPT D'INSTALLATION AUTOMATIQUE - SEYNI PROPERTIES (WINDOWS)
REM Sauvegardez ce script sous le nom "setup_project.bat" et exécutez-le

echo 🏠 Installation du projet Seyni Properties...
echo ==============================================

REM Vérification de Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python n'est pas installé ou pas dans le PATH
    echo Téléchargez Python depuis https://python.org
    pause
    exit /b 1
)

echo ✅ Python détecté

REM 1. Création de l'environnement virtuel
echo 📦 Création de l'environnement virtuel...
python -m venv venv

REM Activation de l'environnement virtuel Windows
call venv\Scripts\activate.bat

echo ✅ Environnement virtuel activé

REM 2. Installation de Django
echo 🔧 Installation de Django...
pip install django==4.2.7

REM 3. Création du projet Django
echo 🏗️ Création du projet Django...
django-admin startproject seyni_properties .

REM 4. Structure des dossiers
echo 📁 Création de la structure des dossiers...

REM Dossier apps
mkdir apps
echo. > apps\__init__.py

REM Apps Django
cd apps
python ..\manage.py startapp accounts
python ..\manage.py startapp properties  
python ..\manage.py startapp landlords
python ..\manage.py startapp tenants
python ..\manage.py startapp contracts
python ..\manage.py startapp payments
python ..\manage.py startapp maintenance
python ..\manage.py startapp employees
python ..\manage.py startapp accounting
python ..\manage.py startapp dashboard
python ..\manage.py startapp notifications
python ..\manage.py startapp portals
python ..\manage.py startapp api
python ..\manage.py startapp core
cd ..

REM Dossiers management commands
mkdir apps\accounts\management\commands
mkdir apps\notifications\management\commands
mkdir apps\payments\management\commands
echo. > apps\accounts\management\__init__.py
echo. > apps\notifications\management\__init__.py
echo. > apps\payments\management\__init__.py
echo. > apps\accounts\management\commands\__init__.py
echo. > apps\notifications\management\commands\__init__.py
echo. > apps\payments\management\commands\__init__.py

REM Autres dossiers
mkdir static\css
mkdir static\js
mkdir static\img
mkdir static\vendor
mkdir media\properties
mkdir media\contracts
mkdir media\receipts
mkdir media\interventions
mkdir media\profiles
mkdir media\reports
mkdir templates\components\modals
mkdir templates\auth
mkdir templates\dashboard
mkdir templates\properties
mkdir templates\tenants
mkdir templates\contracts
mkdir templates\payments
mkdir templates\maintenance
mkdir templates\portals\tenant
mkdir templates\portals\landlord
mkdir templates\portals\employee
mkdir templates\notifications
mkdir templates\reports
mkdir templates\emails
mkdir seyni_properties\settings
mkdir tests
mkdir docs
mkdir scripts\fixtures
mkdir logs
mkdir locale\fr\LC_MESSAGES
mkdir api\v1

REM Fichiers __init__.py
echo. > seyni_properties\settings\__init__.py
echo. > tests\__init__.py
echo. > api\v1\__init__.py

echo ✅ Structure créée

REM 5. Création du requirements.txt
echo 📋 Création du fichier requirements.txt...
(
echo # Django Core
echo Django==4.2.7
echo djangorestframework==3.14.0
echo django-filter==23.3
echo django-cors-headers==4.3.1
echo.
echo # Base de données
echo psycopg2-binary==2.9.7
echo django-environ==0.11.2
echo.
echo # Authentification ^& Permissions
echo djangorestframework-simplejwt==5.3.0
echo django-allauth==0.57.0
echo.
echo # Interface Admin ^& Forms
echo django-crispy-forms==2.1
echo crispy-tailwind==0.5.0
echo django-admin-interface==0.26.0
echo.
echo # Fichiers ^& Médias
echo Pillow==10.0.1
echo django-storages==1.14.2
echo.
echo # PDF ^& Exports
echo weasyprint==60.1
echo reportlab==4.0.4
echo openpyxl==3.1.2
echo django-import-export==3.3.1
echo.
echo # Notifications ^(Twilio^)
echo twilio==8.9.1
echo requests==2.31.0
echo.
echo # Cache ^& Performance
echo redis==5.0.1
echo django-redis==5.4.0
echo.
echo # Monitoring ^& Logs
echo sentry-sdk==1.35.0
echo django-extensions==3.2.3
echo.
echo # Tests
echo pytest==7.4.2
echo pytest-django==4.5.2
echo factory-boy==3.3.0
echo coverage==7.3.2
echo.
echo # Production
echo gunicorn==21.2.0
echo whitenoise==6.6.0
) > requirements.txt

REM 6. Installation des dépendances
echo ⬇️ Installation des dépendances...
pip install -r requirements.txt

REM 7. Fichier .env
echo ⚙️ Création de la configuration...
(
echo # Django
echo DEBUG=True
echo SECRET_KEY=your-secret-key-here-change-in-production
echo ALLOWED_HOSTS=localhost,127.0.0.1
echo.
echo # Base de données
echo DATABASE_URL=sqlite:///db.sqlite3
echo.
echo # Email
echo EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
echo EMAIL_HOST=smtp.gmail.com
echo EMAIL_PORT=587
echo EMAIL_USE_TLS=True
echo EMAIL_HOST_USER=your-email@gmail.com
echo EMAIL_HOST_PASSWORD=your-app-password
echo DEFAULT_FROM_EMAIL=Seyni Properties ^<noreply@seyniproperties.com^>
echo.
echo # Twilio
echo TWILIO_ACCOUNT_SID=your_account_sid_here
echo TWILIO_AUTH_TOKEN=your_auth_token_here
echo TWILIO_PHONE_NUMBER=+1234567890
echo.
echo # URLs
echo FRONTEND_URL=http://localhost:8000
echo SUPPORT_PHONE=+221 XX XXX XX XX
echo COMPANY_NAME=Seyni Properties
echo.
echo # Storage
echo MEDIA_URL=/media/
echo STATIC_URL=/static/
echo.
echo # Debug
echo TWILIO_DEBUG=True
) > .env.example

copy .env.example .env

REM 8. .gitignore
(
echo __pycache__/
echo *.py[cod]
echo *.so
echo .Python
echo *.log
echo db.sqlite3
echo media/
echo staticfiles/
echo .env
echo .env.local
echo venv/
echo .vscode/
echo .idea/
echo .DS_Store
echo logs/*.log
echo htmlcov/
echo .coverage
echo .pytest_cache/
echo node_modules/
echo *.bak
echo Thumbs.db
echo ehthumbs.db
) > .gitignore

REM 9. README
(
echo # Seyni Properties - Logiciel de Gestion Locative
echo.
echo ## Installation rapide ^(Windows^)
echo ```batch
echo # 1. Cloner le projet
echo git clone ^<votre-repo^>
echo cd seyni-properties
echo.
echo # 2. Lancer le script d'installation
echo setup_project.bat
echo.
echo # 3. Démarrer le serveur
echo python manage.py runserver
echo ```
echo.
echo ## Fonctionnalités
echo - 🏠 Gestion des biens immobiliers
echo - 👥 Gestion des locataires et bailleurs  
echo - 📄 Contrats de location
echo - 💰 Suivi des paiements
echo - 🔧 Interventions et maintenance
echo - 📱 Notifications automatiques
echo.
echo ## Technologies
echo - Django 4.2 + PostgreSQL
echo - Twilio ^(SMS/WhatsApp^)
echo - Tailwind CSS + HTMX
) > README.md

REM 10. Initialisation Git
echo 🔧 Initialisation Git...
git init
git add .
git commit -m "Initial commit: Structure complète Seyni Properties"

REM 11. Base de données
echo 🗄️ Configuration de la base de données...
python manage.py makemigrations
python manage.py migrate

echo.
echo 🎉 INSTALLATION TERMINÉE AVEC SUCCÈS !
echo ======================================
echo.
echo 📁 Projet créé dans le dossier actuel
echo 🔗 Pour démarrer le serveur :
echo    python manage.py runserver
echo.
echo 🌐 Puis ouvrez : http://127.0.0.1:8000
echo ⚙️ Admin Django : http://127.0.0.1:8000/admin
echo.
echo 💡 N'oubliez pas de :
echo    1. Créer un superuser : python manage.py createsuperuser
echo    2. Configurer votre .env avec vos clés Twilio
echo    3. Pousser sur GitHub : git remote add origin ^<votre-repo^>
echo.
echo ✅ Bon développement ! 🚀
echo.
pause