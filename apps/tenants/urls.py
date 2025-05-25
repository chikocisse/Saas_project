
# apps/landlords/urls.py
from django.urls import path
from django.http import HttpResponse

app_name = 'landlords'

def temp_view(request):
    return HttpResponse("<h1>🏢 Gestion des Bailleurs</h1><p>Module en construction...</p>")

urlpatterns = [
    path('', temp_view, name='list'),
    path('add/', temp_view, name='add'),
    path('<int:pk>/', temp_view, name='detail'),
]

# apps/tenants/urls.py
from django.urls import path
from django.http import HttpResponse

app_name = 'tenants'

def temp_view(request):
    return HttpResponse("<h1>👥 Gestion des Locataires</h1><p>Module en construction...</p>")

urlpatterns = [
    path('', temp_view, name='list'),
    path('add/', temp_view, name='add'),
    path('<int:pk>/', temp_view, name='detail'),
]