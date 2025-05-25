from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse

def home_view(request):
    return HttpResponse("""
    <h1>🏠 Seyni Properties - Système de Gestion Locative</h1>
    <p>✅ Django configuré avec succès !</p>
    <ul>
        <li><a href="/admin/">Interface d'administration</a></li>
        <li><a href="/dashboard/">Dashboard Manager</a></li>
        <li>Toutes les applications sont configurées</li>
    </ul>
    """)

urlpatterns = [
    # Administration
    path('admin/', admin.site.urls),
    
    # Applications principales
    path('dashboard/', include('apps.dashboard.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('properties/', include('apps.properties.urls')),
    path('landlords/', include('apps.landlords.urls')),
    path('tenants/', include('apps.tenants.urls')),
    path('contracts/', include('apps.contracts.urls')),
    path('payments/', include('apps.payments.urls')),
    path('maintenance/', include('apps.maintenance.urls')),
    path('employees/', include('apps.employees.urls')),
    path('accounting/', include('apps.accounting.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('portals/', include('apps.portals.urls')),
    path('api/', include('apps.api.urls')),
    
    # Page d'accueil
    path('', home_view, name='home'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)