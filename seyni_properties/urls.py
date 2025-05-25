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
        <li>Projet prêt pour le développement</li>
    </ul>
    """)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)