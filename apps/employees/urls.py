from django.urls import path
from django.http import HttpResponse

app_name = 'employees'

def temp_view(request):
    return HttpResponse("<h1>👷 Gestion des Employés</h1><p>Module en construction...</p>")

urlpatterns = [
    path('', temp_view, name='list'),
    path('tasks/', temp_view, name='tasks'),
    path('planning/', temp_view, name='planning'),
]