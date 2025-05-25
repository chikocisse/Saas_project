from django.urls import path
from django.http import HttpResponse

app_name = 'contracts'

def temp_view(request):
    return HttpResponse("<h1>📄 Gestion des Contrats</h1><p>Module en construction...</p>")

urlpatterns = [
    path('', temp_view, name='list'),
    path('add/', temp_view, name='add'),
    path('<int:pk>/', temp_view, name='detail'),
    path('<int:pk>/edit/', temp_view, name='edit'),
    path('active/', temp_view, name='active'),
    path('expiring/', temp_view, name='expiring'),
]