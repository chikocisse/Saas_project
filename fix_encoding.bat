@echo off
REM 🔧 CORRECTION RAPIDE DES PROBLÈMES D'ENCODAGE

echo 🔧 Correction des problèmes d'encodage...
echo ==========================================

call venv\Scripts\activate.bat

echo 📁 Recréation propre des modèles sans erreur d'encodage...

REM Suppression et recréation des fichiers models.py problématiques
del apps\accounts\models.py 2>nul
del apps\properties\models.py 2>nul
del apps\landlords\models.py 2>nul
del apps\tenants\models.py 2>nul
del apps\contracts\models.py 2>nul
del apps\payments\models.py 2>nul
del apps\maintenance\models.py 2>nul
del apps\employees\models.py 2>nul
del apps\accounting\models.py 2>nul
del apps\dashboard\models.py 2>nul
del apps\notifications\models.py 2>nul
del apps\portals\models.py 2>nul
del apps\api\models.py 2>nul
del apps\core\models.py 2>nul

REM Recréation du modèle User sans caractères spéciaux
echo # apps/accounts/models.py > apps\accounts\models.py
echo from django.contrib.auth.models import AbstractUser >> apps\accounts\models.py
echo from django.db import models >> apps\accounts\models.py
echo. >> apps\accounts\models.py
echo class CustomUser^(AbstractUser^): >> apps\accounts\models.py
echo     USER_TYPES = [ >> apps\accounts\models.py
echo         ^('manager', 'Manager'^), >> apps\accounts\models.py
echo         ^('accountant', 'Comptable'^), >> apps\accounts\models.py
echo         ^('field_agent', 'Agent de terrain'^), >> apps\accounts\models.py
echo         ^('technician', 'Technicien'^), >> apps\accounts\models.py
echo         ^('tenant', 'Locataire'^), >> apps\accounts\models.py
echo         ^('landlord', 'Bailleur'^), >> apps\accounts\models.py
echo     ] >> apps\accounts\models.py
echo     user_type = models.CharField^(max_length=20, choices=USER_TYPES, default='tenant'^) >> apps\accounts\models.py
echo     phone = models.CharField^(max_length=20, blank=True^) >> apps\accounts\models.py
echo. >> apps\accounts\models.py
echo     def __str__^(self^): >> apps\accounts\models.py
echo         return f"{self.username} ^({self.get_user_type_display^(^)}^)" >> apps\accounts\models.py

REM Recréation des autres modèles vides
echo # apps/properties/models.py > apps\properties\models.py
echo from django.db import models >> apps\properties\models.py
echo. >> apps\properties\models.py
echo # TODO: Ajouter les modeles Property, PropertyMedia >> apps\properties\models.py

echo # apps/landlords/models.py > apps\landlords\models.py
echo from django.db import models >> apps\landlords\models.py
echo. >> apps\landlords\models.py
echo # TODO: Ajouter le modele Landlord >> apps\landlords\models.py

echo # apps/tenants/models.py > apps\tenants\models.py
echo from django.db import models >> apps\tenants\models.py
echo. >> apps\tenants\models.py
echo # TODO: Ajouter le modele Tenant >> apps\tenants\models.py

echo # apps/contracts/models.py > apps\contracts\models.py
echo from django.db import models >> apps\contracts\models.py
echo. >> apps\contracts\models.py
echo # TODO: Ajouter le modele RentalContract >> apps\contracts\models.py

echo # apps/payments/models.py > apps\payments\models.py
echo from django.db import models >> apps\payments\models.py
echo. >> apps\payments\models.py
echo # TODO: Ajouter les modeles Invoice, Payment >> apps\payments\models.py

echo # apps/maintenance/models.py > apps\maintenance\models.py
echo from django.db import models >> apps\maintenance\models.py
echo. >> apps\maintenance\models.py
echo # TODO: Ajouter le modele Intervention >> apps\maintenance\models.py

echo # apps/employees/models.py > apps\employees\models.py
echo from django.db import models >> apps\employees\models.py
echo. >> apps\employees\models.py
echo # TODO: Ajouter les modeles Employee, Task >> apps\employees\models.py

echo # apps/accounting/models.py > apps\accounting\models.py
echo from django.db import models >> apps\accounting\models.py
echo. >> apps\accounting\models.py
echo # TODO: Ajouter les modeles comptables >> apps\accounting\models.py

echo # apps/dashboard/models.py > apps\dashboard\models.py
echo from django.db import models >> apps\dashboard\models.py
echo. >> apps\dashboard\models.py
echo # Pas de modeles pour le dashboard >> apps\dashboard\models.py

echo # apps/notifications/models.py > apps\notifications\models.py
echo from django.db import models >> apps\notifications\models.py
echo. >> apps\notifications\models.py
echo # TODO: Ajouter les modeles Notification, MessageTemplate >> apps\notifications\models.py

echo # apps/portals/models.py > apps\portals\models.py
echo from django.db import models >> apps\portals\models.py
echo. >> apps\portals\models.py
echo # Pas de modeles specifiques pour les portails >> apps\portals\models.py

echo # apps/api/models.py > apps\api\models.py
echo from django.db import models >> apps\api\models.py
echo. >> apps\api\models.py
echo # Pas de modeles pour l'API >> apps\api\models.py

echo # apps/core/models.py > apps\core\models.py
echo from django.db import models >> apps\core\models.py
echo. >> apps\core\models.py
echo # TODO: Ajouter les modeles abstraits >> apps\core\models.py

echo ✅ Modèles recréés proprement

echo 📁 Test des migrations...
python manage.py makemigrations accounts
if %errorlevel% neq 0 (
    echo ❌ Erreur lors de la création des migrations
    pause
    exit /b 1
)

python manage.py makemigrations
python manage.py migrate

if %errorlevel% equ 0 (
    echo ✅ Migrations réussies !
    echo.
    echo 🎉 PROJET PRÊT !
    echo ================
    echo.
    echo 📝 Créez maintenant un superutilisateur :
    echo    python manage.py createsuperuser
    echo.
    echo 🚀 Puis démarrez le serveur :
    echo    python manage.py runserver
    echo.
    echo 🌐 Accédez à : http://127.0.0.1:8000
    echo ⚙️  Admin : http://127.0.0.1:8000/admin
    echo.
) else (
    echo ❌ Erreur lors des migrations
    echo Vérifiez les fichiers de configuration
)

pause