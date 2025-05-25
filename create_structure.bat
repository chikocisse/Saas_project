@echo off
REM 🏗️ SCRIPT DE CRÉATION DE LA STRUCTURE COMPLÈTE - FICHIERS VIDES
REM Ce script crée tous les fichiers de la structure sans le contenu

echo 🏗️ Création de la structure complète Seyni Properties...
echo ========================================================

call venv\Scripts\activate.bat

echo 📁 Création des dossiers de base...

REM Création des dossiers principaux
mkdir static\css 2>nul
mkdir static\js 2>nul
mkdir static\img 2>nul
mkdir static\vendor\htmx 2>nul
mkdir static\vendor\alpine 2>nul
mkdir static\vendor\tailwind 2>nul
mkdir static\vendor\chart.js 2>nul

mkdir media\properties\photos 2>nul
mkdir media\properties\documents 2>nul
mkdir media\contracts 2>nul
mkdir media\receipts 2>nul
mkdir media\interventions 2>nul
mkdir media\profiles 2>nul
mkdir media\reports 2>nul

mkdir templates\components\modals 2>nul
mkdir templates\auth 2>nul
mkdir templates\dashboard 2>nul
mkdir templates\properties 2>nul
mkdir templates\tenants 2>nul
mkdir templates\contracts 2>nul
mkdir templates\payments 2>nul
mkdir templates\maintenance 2>nul
mkdir templates\portals\tenant 2>nul
mkdir templates\portals\landlord 2>nul
mkdir templates\portals\employee 2>nul
mkdir templates\notifications 2>nul
mkdir templates\reports 2>nul
mkdir templates\emails 2>nul

mkdir locale\fr\LC_MESSAGES 2>nul
mkdir locale\wo\LC_MESSAGES 2>nul

mkdir tests\test_models 2>nul
mkdir tests\test_views 2>nul
mkdir tests\test_api 2>nul
mkdir tests\test_services 2>nul
mkdir tests\test_integration 2>nul

mkdir docs 2>nul
mkdir scripts\fixtures 2>nul
mkdir logs 2>nul

echo ✅ Dossiers créés

echo 📄 Création des fichiers dans les apps...

REM Fichiers pour chaque app Django
for %%a in (properties landlords tenants contracts payments maintenance employees accounting dashboard notifications portals api core) do (
    echo. > apps\%%a\forms.py
    echo. > apps\%%a\serializers.py
    echo. > apps\%%a\urls.py
    echo. > apps\%%a\utils.py
    echo. > apps\%%a\filters.py
    echo. > apps\%%a\signals.py
    echo. > apps\%%a\managers.py
    echo. > apps\%%a\permissions.py
    echo. > apps\%%a\decorators.py
)

REM Fichiers spéciaux pour certaines apps
echo. > apps\contracts\customForm.py
echo. > apps\payments\services.py
echo. > apps\payments\webhooks.py
echo. > apps\accounting\reports.py
echo. > apps\dashboard\charts.py
echo. > apps\portals\tenant_views.py
echo. > apps\portals\landlord_views.py
echo. > apps\portals\employee_views.py
echo. > apps\api\authentication.py
echo. > apps\api\v1\views.py
echo. > apps\api\v1\urls.py
echo. > apps\api\v1\permissions.py
echo. > apps\api\v1\pagination.py
echo. > apps\api\v1\serializers.py
echo. > apps\core\validators.py
echo. > apps\core\mixins.py
echo. > apps\core\pagination.py
echo. > apps\core\exceptions.py

echo ✅ Fichiers des apps créés

echo 🎨 Création des fichiers CSS...

REM Fichiers CSS
echo. > static\css\base.css
echo. > static\css\dashboard.css
echo. > static\css\portals.css
echo. > static\css\admin.css

echo ✅ Fichiers CSS créés

echo 📱 Création des fichiers JavaScript...

REM Fichiers JavaScript
echo. > static\js\base.js
echo. > static\js\dashboard.js
echo. > static\js\htmx-extensions.js
echo. > static\js\alpine-components.js

echo ✅ Fichiers JavaScript créés

echo 🖼️ Création des fichiers d'images placeholder...

REM Fichiers images placeholder (vides pour l'instant)
echo. > static\img\logo.png
echo. > static\img\favicon.ico
mkdir static\img\placeholders 2>nul

echo ✅ Fichiers images créés

echo 📄 Création des templates HTML...

REM Templates de base
echo. > templates\base.html

REM Composants
echo. > templates\components\navbar.html
echo. > templates\components\sidebar.html
echo. > templates\components\breadcrumb.html
echo. > templates\components\pagination.html
echo. > templates\components\modals\confirm_delete.html
echo. > templates\components\modals\form_modal.html

REM Templates d'authentification
echo. > templates\auth\login.html
echo. > templates\auth\register.html
echo. > templates\auth\password_reset.html
echo. > templates\auth\profile.html

REM Templates dashboard
echo. > templates\dashboard\index.html
echo. > templates\dashboard\stats_cards.html
echo. > templates\dashboard\charts.html

REM Templates properties
echo. > templates\properties\list.html
echo. > templates\properties\detail.html
echo. > templates\properties\form.html
echo. > templates\properties\gallery.html

REM Templates tenants
echo. > templates\tenants\list.html
echo. > templates\tenants\detail.html
echo. > templates\tenants\form.html

REM Templates contracts
echo. > templates\contracts\list.html
echo. > templates\contracts\detail.html
echo. > templates\contracts\form.html

REM Templates payments
echo. > templates\payments\invoices_list.html
echo. > templates\payments\payment_form.html
echo. > templates\payments\receipts.html

REM Templates maintenance
echo. > templates\maintenance\interventions_list.html
echo. > templates\maintenance\intervention_detail.html
echo. > templates\maintenance\report_form.html

REM Templates portails tenant
echo. > templates\portals\tenant\dashboard.html
echo. > templates\portals\tenant\payments.html
echo. > templates\portals\tenant\contracts.html
echo. > templates\portals\tenant\support.html

REM Templates portails landlord
echo. > templates\portals\landlord\dashboard.html
echo. > templates\portals\landlord\properties.html
echo. > templates\portals\landlord\reports.html

REM Templates portails employee
echo. > templates\portals\employee\dashboard.html
echo. > templates\portals\employee\tasks.html
echo. > templates\portals\employee\interventions.html

REM Templates notifications
echo. > templates\notifications\list.html
echo. > templates\notifications\templates_manage.html
echo. > templates\notifications\export_whatsapp.html

REM Templates reports
echo. > templates\reports\financial.html
echo. > templates\reports\occupancy.html
echo. > templates\reports\maintenance.html

REM Templates emails
echo. > templates\emails\base_email.html
echo. > templates\emails\welcome_tenant.html
echo. > templates\emails\payment_reminder.html
echo. > templates\emails\contract_expiry.html

echo ✅ Templates HTML créés

echo 🌍 Création des fichiers de localisation...

REM Fichiers de localisation
echo. > locale\fr\LC_MESSAGES\django.po
echo. > locale\fr\LC_MESSAGES\django.mo
echo. > locale\wo\LC_MESSAGES\django.po
echo. > locale\wo\LC_MESSAGES\django.mo

echo ✅ Fichiers de localisation créés

echo 🧪 Création des fichiers de tests...

REM Fichiers de tests
echo. > tests\__init__.py
echo. > tests\conftest.py
echo. > tests\factories.py
echo. > tests\test_models\__init__.py
echo. > tests\test_models\test_accounts.py
echo. > tests\test_models\test_properties.py
echo. > tests\test_models\test_tenants.py
echo. > tests\test_views\__init__.py
echo. > tests\test_views\test_dashboard.py
echo. > tests\test_views\test_properties.py
echo. > tests\test_api\__init__.py
echo. > tests\test_api\test_properties.py
echo. > tests\test_services\__init__.py
echo. > tests\test_services\test_notifications.py
echo. > tests\test_integration\__init__.py
echo. > tests\test_integration\test_workflows.py

echo ✅ Fichiers de tests créés

echo 📚 Création des fichiers de documentation...

REM Documentation
echo. > docs\README.md
echo. > docs\INSTALL.md
echo. > docs\API.md
echo. > docs\DEPLOY.md
echo. > docs\CHANGELOG.md

echo ✅ Documentation créée

echo 🔨 Création des scripts utilitaires...

REM Scripts
echo. > scripts\setup_dev.sh
echo. > scripts\deploy_hostinger.sh
echo. > scripts\backup.sh
echo. > scripts\install_requirements.sh

REM Fixtures
echo. > scripts\fixtures\default_users.json
echo. > scripts\fixtures\message_templates.json
echo. > scripts\fixtures\sample_properties.json

echo ✅ Scripts créés

echo 📝 Création des fichiers de logs...

REM Fichiers de logs (vides)
echo. > logs\django.log
echo. > logs\notifications.log
echo. > logs\payments.log

echo ✅ Fichiers de logs créés

echo 📋 Création de fichiers de configuration additionnels...

REM Fichiers de configuration
echo. > .gitattributes
echo. > .editorconfig
echo. > pytest.ini
echo. > setup.cfg

echo ✅ Fichiers de configuration créés

echo 🎯 Création d'un fichier d'inventaire de la structure...

REM Création d'un fichier qui liste tous les fichiers créés
(
echo # STRUCTURE COMPLÈTE CRÉÉE - %date% %time%
echo.
echo ## Fichiers Apps Django créés:
dir apps\*\*.py /s /b
echo.
echo ## Templates HTML créés:
dir templates\*.html /s /b
echo.
echo ## Fichiers statiques créés:
dir static\*.* /s /b
echo.
echo ## Tests créés:
dir tests\*.py /s /b
echo.
echo ## Documentation créée:
dir docs\*.md /s /b
echo.
echo ## Scripts créés:
dir scripts\*.* /s /b
) > STRUCTURE_INVENTAIRE.md

echo ""
echo 🎉 STRUCTURE COMPLÈTE CRÉÉE !
echo ==============================
echo ""
echo 📊 Résumé de ce qui a été créé :
echo    ✅ Tous les dossiers de la structure
echo    ✅ Fichiers Python pour chaque app Django
echo    ✅ Templates HTML complets
echo    ✅ Fichiers CSS et JavaScript
echo    ✅ Structure de tests
echo    ✅ Documentation de base
echo    ✅ Scripts utilitaires
echo    ✅ Fichiers de localisation
echo    ✅ Configuration de logs
echo ""
echo 📋 Un inventaire complet a été créé dans : STRUCTURE_INVENTAIRE.md
echo ""
echo 💡 Tous les fichiers sont VIDES et prêts à être remplis !
echo ""
echo 🚀 Prochaines étapes :
echo    1. Remplir les modèles Django
echo    2. Créer les vues et templates
echo    3. Ajouter le CSS et JavaScript
echo    4. Configurer les tests
echo ""
echo ✅ Structure Seyni Properties prête pour le développement !
echo ""
pause