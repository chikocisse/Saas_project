from django.urls import path
from django.http import HttpResponse

app_name = 'payments'

def temp_view(request):
    return HttpResponse("<h1>💰 Gestion des Paiements</h1><p>Module en construction...</p>")

urlpatterns = [
    path('invoices/', temp_view, name='invoices_list'),
    path('payments/', temp_view, name='payments_list'),
    path('overdue/', temp_view, name='overdue_invoices'),
    path('reports/', temp_view, name='reports'),
]