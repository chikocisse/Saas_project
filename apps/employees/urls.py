# apps/employees/urls.py - URLS COMPLÈTES AVEC INTERFACE MOBILE

from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    # === VUES DESKTOP (EXISTANTES) ===
    path('', views.employees_list_view, name='list'),
    path('tasks/', views.TasksListView.as_view(), name='tasks'),
    path('tasks/<int:task_id>/', views.task_detail_view, name='task_detail'),
    path('tasks/<int:task_id>/start/', views.task_start, name='task_start'),
    path('tasks/<int:task_id>/complete/', views.task_complete, name='task_complete'),
    path('tasks/create/', views.TaskCreateView.as_view(), name='task_create'),
    path('tasks/<int:pk>/edit/', views.TaskUpdateView.as_view(), name='task_edit'),
    path('planning/', views.planning_view, name='planning'),
    
    # === NOUVELLES VUES MOBILES PWA ===
    
    # Dashboard mobile principal
    path('mobile/', views.employee_dashboard_mobile, name='employee_dashboard_mobile'),
    path('mobile/dashboard/', views.employee_dashboard_mobile, name='mobile_dashboard'),
    
    # Gestion des tâches mobile
    path('mobile/tasks/', views.my_tasks_mobile, name='my_tasks_mobile'),
    path('mobile/tasks/<int:task_id>/', views.task_detail_mobile, name='task_detail_mobile'),
    path('mobile/tasks/<int:task_id>/start/', views.task_start_mobile, name='task_start_mobile'),
    path('mobile/tasks/<int:task_id>/complete/', views.task_complete_mobile, name='task_complete_mobile'),
    
    # Gestion des interventions mobile
    path('mobile/interventions/', views.my_interventions_mobile, name='my_interventions_mobile'),
    path('mobile/interventions/<int:intervention_id>/', views.intervention_detail_mobile, name='intervention_detail_mobile'),
    path('mobile/interventions/<int:intervention_id>/start/', views.intervention_start_mobile, name='intervention_start_mobile'),
    path('mobile/interventions/<int:intervention_id>/complete/', views.intervention_complete_mobile, name='intervention_complete_mobile'),
    
    # Upload de médias mobile
    path('mobile/upload/<str:item_type>/<int:item_id>/', views.upload_media_mobile, name='upload_media_mobile'),
    
    # Rapports rapides mobile
    path('mobile/report/<str:item_type>/<int:item_id>/', views.quick_report_mobile, name='quick_report_mobile'),
    
    # Planning mobile
    path('mobile/schedule/', views.my_schedule_mobile, name='my_schedule_mobile'),
    
    # === APIs MOBILES ===
    
    # API pour données offline
    path('api/mobile/offline-data/', views.offline_data_api, name='offline_data_api'),
    
    # API statistiques personnelles
    path('api/mobile/my-stats/', views.my_stats_api, name='my_stats_api'),
    
    # === PWA SUPPORT ===
    
    # Manifest PWA
    path('mobile/manifest.json', views.pwa_manifest, name='pwa_manifest'),
    
    # Service Worker
    path('mobile/sw.js', views.service_worker, name='service_worker'),
    
    # === APIs DESKTOP (EXISTANTES) ===
    path('api/tasks/calendar/', views.tasks_calendar_api, name='tasks_calendar_api'),
    path('api/tasks/stats/', views.task_stats_api, name='task_stats_api'),
]