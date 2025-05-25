@echo off
REM 🚀 SCRIPT DE DÉMARRAGE RAPIDE - SEYNI PROPERTIES

echo 🏠 Démarrage de Seyni Properties...
echo ====================================

REM Activation de l'environnement virtuel
call venv\Scripts\activate.bat

REM Migrations
echo 📊 Application des migrations...
python manage.py makemigrations
python manage.py migrate

REM Création des templates par défaut
echo 📝 Création des templates de notifications...
python manage.py create_default_templates

REM Collecte des fichiers statiques
echo 📁 Collecte des fichiers statiques...
python manage.py collectstatic --noinput

REM Démarrage du serveur
echo 🚀 Démarrage du serveur de développement...
echo.
echo 🌐 Serveur disponible sur: http://127.0.0.1:8000
echo ⚙️  Interface admin: http://127.0.0.1:8000/admin
echo.
python manage.py runserver
