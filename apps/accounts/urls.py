from django.urls import path
from django.contrib.auth import views as auth_views
from django.http import HttpResponse

app_name = 'accounts'

# Vues temporaires
def temp_view(request):
    return HttpResponse("<h1>Page en construction</h1><p>Cette fonctionnalité sera bientôt disponible.</p>")

urlpatterns = [
    # Authentification basique
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Pages temporaires
    path('register/', temp_view, name='register'),
    path('profile/', temp_view, name='profile'),
    path('profile/edit/', temp_view, name='profile_edit'),
    
    # Mots de passe
    path('password-change/', auth_views.PasswordChangeView.as_view(), name='password_change'),
    path('password-reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
]