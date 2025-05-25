@echo off
REM 🚀 SCRIPT DE DÉMARRAGE SIMPLE

echo 🏠 Démarrage de Seyni Properties...
echo ====================================

call venv\Scripts\activate.bat

echo 🌐 Serveur disponible sur: http://127.0.0.1:8000
echo ⚙️  Interface admin: http://127.0.0.1:8000/admin
echo 💡 Créez un superuser avec: python manage.py createsuperuser
echo.
python manage.py runserver
