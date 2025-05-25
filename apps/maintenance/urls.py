from django.urls import path
from django.http import HttpResponse

app_name = 'maintenance'

def temp_view(request):
    return HttpResponse("<h1>🔧 Maintenance & Interventions</h1><p>Module en construction...</p>")

urlpatterns = [
    path('interventions/', temp_view, name='interventions_list'),
    path('interventions/add/', temp_view, name='intervention_add'),
    path('interventions/<int:pk>/', temp_view, name='intervention_detail'),
    path('interventions/pending/', temp_view, name='pending_interventions'),
    path('interventions/urgent/', temp_view, name='urgent_interventions'),
]