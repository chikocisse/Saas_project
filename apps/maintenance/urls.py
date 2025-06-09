# apps/maintenance/urls.py
from django.urls import path
from . import views

app_name = 'maintenance'

urlpatterns = [
    # === VUE PRINCIPALE ===
    path('', views.InterventionsListView.as_view(), name='index'),
    
    # === LISTE ET FILTRES ===
    path('interventions/', views.InterventionsListView.as_view(), name='interventions_list'),
    path('pending/', views.InterventionsListView.as_view(), {'status': 'signale'}, name='pending_interventions'),
    path('urgent/', views.InterventionsListView.as_view(), {'priority': 'urgente'}, name='urgent_interventions'),
    
    # === CRUD INTERVENTIONS ===
    # Utiliser les nouvelles vues avec formulaires Django
    path('create/', views.InterventionCreateView.as_view(), name='intervention_create'),
    path('<int:intervention_id>/', views.intervention_detail_view, name='intervention_detail'),
    path('<int:intervention_id>/edit/', views.InterventionUpdateView.as_view(), name='intervention_edit'),
    path('<int:intervention_id>/delete/', views.intervention_delete_view, name='intervention_delete'),
    
    # === ACTIONS SUR INTERVENTIONS ===
    path('<int:intervention_id>/assign/', views.intervention_assign_view, name='intervention_assign'),
    path('<int:intervention_id>/start/', views.intervention_start_view, name='intervention_start'),
    path('<int:intervention_id>/complete/', views.intervention_complete_view, name='intervention_complete'),
    
    # === UPLOAD DE MÉDIAS ===
    path('<int:intervention_id>/upload/', views.intervention_upload_media_view, name='intervention_upload_media'),
    
    # === APIs ===
    path('api/stats/', views.interventions_stats_api, name='interventions_stats_api'),
    path('api/calendar/', views.intervention_calendar_api, name='intervention_calendar_api'),
    
    # === URLs DE COMPATIBILITÉ (si nécessaire) ===
    # Gardez ces URLs seulement si vous avez encore du code qui les utilise
    # path('interventions/create/', views.intervention_create_view_function, name='intervention_create_old'),
    # path('interventions/<int:intervention_id>/edit/', views.intervention_edit_view_function, name='intervention_edit_old'),
]