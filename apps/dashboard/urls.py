# apps/dashboard/urls.py

from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Dashboard principal
    path('', views.DashboardView.as_view(), name='index'),
    
    # Vues d'ensemble spécialisées
    path('properties/', views.PropertiesOverviewView.as_view(), name='properties_overview'),
    path('financial/', views.FinancialOverviewView.as_view(), name='financial_overview'),
    
    # APIs pour données dynamiques (AJAX)
    path('api/stats/', views.dashboard_stats_api, name='stats_api'),
    path('api/revenue/', views.dashboard_revenue_api, name='revenue_api'),
    path('api/alerts/', views.dashboard_alerts_api, name='alerts_api'),
    
    # Actions rapides (Quick Actions)
    path('quick-add-property/', views.quick_add_property, name='quick_add_property'),
    path('quick-add-landlord/', views.quick_add_landlord, name='quick_add_landlord'),  # AJOUTER CETTE LIGNE
    
    # API pour chargement dynamique
    path('api/landlords/', views.get_landlords_for_property, name='landlords_api'),
    
    # Actions rapides depuis alertes
]