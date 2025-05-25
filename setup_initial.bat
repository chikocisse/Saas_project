@echo off
REM 🔧 SCRIPT DE CONFIGURATION INITIALE

echo 🔧 Configuration initiale de Seyni Properties...
echo ==============================================

REM Activation de l'environnement virtuel
call venv\Scripts\activate.bat

REM Installation des dépendances si nécessaire
echo 📦 Vérification des dépendances...
pip install -r requirements.txt

REM Création des migrations
echo 📊 Création des migrations...
python manage.py makemigrations accounts
python manage.py makemigrations properties
python manage.py makemigrations landlords
python manage.py makemigrations tenants
python manage.py makemigrations contracts
python manage.py makemigrations payments
python manage.py makemigrations maintenance
python manage.py makemigrations employees
python manage.py makemigrations accounting
python manage.py makemigrations dashboard
python manage.py makemigrations notifications
python manage.py makemigrations portals
python manage.py makemigrations core

REM Application des migrations
echo 📋 Application des migrations...
python manage.py migrate

REM Création des templates de notifications
echo 📝 Création des templates de notifications...
python manage.py create_default_templates

REM Collecte des fichiers statiques
echo 📁 Collecte des fichiers statiques...
python manage.py collectstatic --noinput

echo ✅ Configuration terminée !
echo.
echo 💡 Prochaines étapes:
echo    1. Créer un superutilisateur: python manage.py createsuperuser
echo    2. Configurer vos clés Twilio dans le fichier .env
echo    3. Démarrer le serveur: start_dev.bat
echo.
pause
