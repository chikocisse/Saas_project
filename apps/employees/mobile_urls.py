# apps/employees/mobile_urls.py
from django.urls import path
from . import views

app_name = 'employees_mobile'

urlpatterns = [
    # === DASHBOARD MOBILE ===
    path('', views.employee_dashboard_mobile, name='dashboard'),
    path('dashboard/', views.employee_dashboard_mobile, name='dashboard_alt'),
    
    # === TÂCHES MOBILE ===
    path('tasks/', views.my_tasks_mobile, name='tasks'),
    path('tasks/<int:task_id>/', views.task_detail_mobile, name='task_detail'),
    path('tasks/<int:task_id>/start/', views.task_start_mobile, name='task_start'),
    path('tasks/<int:task_id>/complete/', views.task_complete_mobile, name='task_complete'),
    path('tasks/<int:task_id>/complete-form/', views.task_complete_form_mobile, name='task_complete_form'),
    
    # === INTERVENTIONS MOBILE ===
    path('interventions/', views.my_interventions_mobile, name='interventions'),
    path('interventions/<int:intervention_id>/', views.intervention_detail_mobile, name='intervention_detail'),
    path('interventions/<int:intervention_id>/start/', views.intervention_start_mobile, name='intervention_start'),
    path('interventions/<int:intervention_id>/complete/', views.intervention_complete_mobile, name='intervention_complete'),
    
    # === PLANNING MOBILE ===
    path('schedule/', views.my_schedule_mobile, name='schedule'),
    path('schedule/<str:date>/', views.day_schedule_mobile, name='day_schedule'),
    
    # === UPLOAD DE MÉDIAS ===
    path('upload/<str:item_type>/<int:item_id>/', views.upload_media_mobile, name='upload_media'),
    path('photo/upload/', views.photo_upload_mobile, name='photo_upload'),
    
    # === RAPPORTS RAPIDES ===
    path('report/<str:item_type>/<int:item_id>/', views.quick_report_mobile, name='quick_report'),
    
    # === PROFIL MOBILE ===
    path('profile/', views.profile_mobile, name='profile'),
    path('profile/update/', views.profile_update_mobile, name='profile_update'),
    path('settings/', views.settings_mobile, name='settings'),
    
    # === APIs MOBILE ===
    path('api/stats/', views.mobile_task_quick_stats, name='stats_api'),
    path('api/notifications/', views.mobile_check_notifications, name='notifications_api'),
    path('api/location/update/', views.mobile_update_location, name='location_update'),
    path('api/sync/', views.mobile_offline_sync, name='offline_sync'),
    path('api/day-schedule/', views.day_schedule_api, name='day_schedule_api'),
    
    # === PWA ===
    path('manifest.json', views.pwa_manifest, name='manifest'),
    path('sw.js', views.service_worker, name='service_worker'),
    path('offline/', views.offline_page, name='offline'),
    
    # === FEEDBACK ===
    path('feedback/', views.feedback_mobile, name='feedback'),
    path('help/', views.help_mobile, name='help'),
]
