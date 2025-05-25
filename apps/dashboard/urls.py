from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Dashboard principal
    path('', views.DashboardView.as_view(), name='index'),
    
    # Vues détaillées
    path('properties/', views.PropertiesOverviewView.as_view(), name='properties_overview'),
    path('financial/', views.FinancialOverviewView.as_view(), name='financial_overview'),
    
    # APIs pour AJAX
    path('api/stats/', views.dashboard_stats_api, name='stats_api'),
    path('api/revenue/', views.dashboard_revenue_api, name='revenue_api'),
]