from django.urls import path
from django.http import HttpResponse

app_name = 'portals'

def temp_view(request):
    return HttpResponse("<h1>🌐 Portails Utilisateurs</h1><p>Module en construction...</p>")

urlpatterns = [
    path('tenant/', temp_view, name='tenant'),
    path('landlord/', temp_view, name='landlord'),
    path('employee/', temp_view, name='employee'),
]