# apps/dashboard/urls.py - Version complète mise à jour
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Vues principales
    path('', views.DashboardView.as_view(), name='index'),
    path('properties/', views.PropertiesOverviewView.as_view(), name='properties_overview'),
    path('financial/', views.FinancialOverviewView.as_view(), name='financial_overview'),
    path('analytics/', views.AnalyticsView.as_view(), name='analytics'),
    path('enregistrements/', views.enregistrements_view, name='enregistrements'),
    
    # NOUVELLE Vue unifiée tâches & interventions
    path('tasks-interventions/', views.tasks_interventions_unified_view, name='tasks_interventions'),
    
    # APIs pour statistiques et données en temps réel
    path('api/stats/', views.dashboard_stats_api, name='stats_api'),
    path('api/revenue/', views.dashboard_revenue_api, name='revenue_api'),
    path('api/weather/', views.dashboard_weather_api, name='weather_api'),
    path('api/alerts/', views.dashboard_alerts_api, name='alerts_api'),
    
    # Dashboards spécialisés
    path('manager/', views.manager_dashboard_view, name='manager_dashboard'),
    path('accountant/', views.accountant_dashboard_view, name='accountant_dashboard'),
    path('employee/', views.employee_dashboard_redirect, name='employee_dashboard'),
    
    # Actions rapides
    path('api/quick-action/', views.dashboard_quick_action, name='quick_action'),
    
    # APIs pour les formulaires modaux
    path('api/landlords/', views.get_landlords_for_property, name='landlords_api'),
    
    # Ajouts rapides via modals
    path('quick/property/', views.quick_add_property, name='quick_add_property'),
    path('quick/landlord/', views.quick_add_landlord, name='quick_add_landlord'),
    path('quick/task/', views.quick_add_task, name='quick_add_task'),
    
    # Nouvelles vues d'enregistrement
    path('nouveau/bien/', views.nouveau_bien, name='nouveau_bien'),
    path('nouveau/locataire/', views.nouveau_locataire, name='nouveau_locataire'),
    path('nouveau/bailleur/', views.nouveau_bailleur, name='nouveau_bailleur'),
    path('nouveau/contrat/', views.nouveau_contrat, name='nouveau_contrat'),
    path('nouveau/tache/', views.nouvelle_tache, name='nouvelle_tache'),
    path('nouveau/employe/', views.nouvel_employe, name='nouvel_employe'),
    path('nouveau/intervention/', views.nouvelle_intervention, name='nouvelle_intervention'),
    path('nouveau/paiement/', views.nouveau_paiement, name='nouveau_paiement'),
    
    # APIs pour les employés
    path('api/employee/<int:employee_id>/availability/', views.get_employee_availability, name='employee_availability'),
    path('api/task/quick-add/', views.quick_add_task_ajax, name='quick_add_task_ajax'),
    path('api/stats/', views.dashboard_stats_api, name='dashboard_stats_api'),
    path('api/recent-activities/', views.recent_activities_api, name='recent_activities_api'),

    
    # === NOUVELLES URLs pour actions tâches ===
    path('tasks/<int:task_id>/start/', views.task_start_action, name='task_start'),
    path('tasks/<int:task_id>/complete/', views.task_complete_action, name='task_complete'),
    path('tasks/<int:task_id>/cancel/', views.task_cancel_action, name='task_cancel'),
    path('tasks/<int:task_id>/priority/', views.task_priority_action, name='task_priority'),
    path('tasks/<int:task_id>/duplicate/', views.task_duplicate_action, name='task_duplicate'),
    
    # === NOUVELLES URLs pour actions interventions ===
    path('interventions/<int:intervention_id>/assign/', views.intervention_assign_action, name='intervention_assign'),
    path('interventions/<int:intervention_id>/start/', views.intervention_start_action, name='intervention_start'),
    path('interventions/<int:intervention_id>/complete/', views.intervention_complete_action, name='intervention_complete'),
    path('interventions/<int:intervention_id>/cancel/', views.intervention_cancel_action, name='intervention_cancel'),
    path('interventions/<int:intervention_id>/duplicate/', views.intervention_duplicate_action, name='intervention_duplicate'),
    path('interventions/<int:intervention_id>/rate/', views.intervention_rate_action, name='intervention_rate'),
    
    # === URLs pour actions en lot ===
    path('bulk-assign/', views.bulk_assign_action, name='bulk_assign'),
    path('bulk-status/', views.bulk_status_action, name='bulk_status'),
    path('bulk-priority/', views.bulk_priority_action, name='bulk_priority'),
    
    # === URL pour export ===
    path('export/', views.export_data_view, name='export_data'),
]