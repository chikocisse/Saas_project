from django.urls import path
from . import views

app_name = 'contracts'

urlpatterns = [
    # URLs principales - correspondent exactement à vos vues
    path('', views.contract_list_view, name='list'),
    path('create/', views.contract_create_view, name='create'),
    path('<int:pk>/', views.contract_detail_view, name='detail'),
    path('<int:pk>/edit/', views.contract_edit_view, name='edit'),
    path('<int:pk>/delete/', views.contract_delete_view, name='delete'),
    
    # URLs PDF - versions temporaires sans erreur
    path('<int:pk>/download-pdf/', views.contract_download_pdf, name='download_pdf'),
    path('<int:pk>/print/', views.contract_print_view, name='print'),
    
    # API endpoints
    path('api/list/', views.contract_api_list, name='api_list'),
    path('api/stats/', views.contract_stats_api, name='stats_api'),
    path('<int:pk>/api/info/', views.contract_pdf_info, name='pdf_info'),
]