# apps/accounts/views.py
from django.contrib.auth import authenticate, login
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect

class CustomLoginView(LoginView):
    """Vue de connexion personnalisée avec redirection basée sur le type d'utilisateur"""
    template_name = 'home.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        """Redirection basée sur le type d'utilisateur"""
        user = self.request.user
        
        if not user.is_authenticated:
            return reverse_lazy('home')
        
        # Redirection selon le type d'utilisateur
        if user.user_type == 'manager':
            return reverse_lazy('dashboard:manager_dashboard')
        elif user.user_type == 'accountant':
            return reverse_lazy('dashboard:accountant_dashboard')
        elif user.user_type in ['agent_terrain', 'technicien']:
            return reverse_lazy('employees:employee_dashboard_mobile')
        elif user.user_type == 'tenant':
            return reverse_lazy('portals:tenant_portal')
        elif user.user_type == 'landlord':
            return reverse_lazy('portals:landlord_portal')
        elif user.is_superuser or user.is_staff:
            return reverse_lazy('admin:index')
        else:
            return reverse_lazy('dashboard:index')
    
    def form_valid(self, form):
        """Traitement après connexion réussie"""
        response = super().form_valid(form)
        
        # Message de bienvenue personnalisé
        user = self.request.user
        if user.user_type in ['agent_terrain', 'technicien']:
            messages.success(self.request, f"Bienvenue {user.get_full_name()} ! Voici vos tâches du jour.")
        elif user.user_type == 'manager':
            messages.success(self.request, f"Bienvenue {user.get_full_name()} ! Voici votre tableau de bord manager.")
        else:
            messages.success(self.request, f"Bienvenue {user.get_full_name()} !")
        
        return response
    
    def form_invalid(self, form):
        """Traitement en cas d'erreur de connexion"""
        messages.error(self.request, "Identifiants incorrects. Veuillez réessayer.")
        return super().form_invalid(form)


def custom_login_post_view(request):
    """Vue pour traiter la connexion depuis la page d'accueil"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember')
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                if user.is_active:
                    login(request, user)
                    
                    # Gestion "Se souvenir de moi"
                    if not remember_me:
                        request.session.set_expiry(0)  # Session expire à la fermeture du navigateur
                    
                    # Redirection basée sur le type d'utilisateur
                    if user.user_type == 'manager':
                        messages.success(request, f"Bienvenue {user.get_full_name()} ! Voici votre tableau de bord manager.")
                        return redirect('dashboard:manager_dashboard')
                    elif user.user_type == 'accountant':
                        messages.success(request, f"Bienvenue {user.get_full_name()} ! Voici votre tableau de bord comptable.")
                        return redirect('dashboard:accountant_dashboard')
                    elif user.user_type in ['agent_terrain', 'technicien']:
                        messages.success(request, f"Bienvenue {user.get_full_name()} ! Voici vos tâches du jour.")
                        return redirect('employees:employee_dashboard_mobile')
                    elif user.user_type == 'tenant':
                        messages.success(request, f"Bienvenue {user.get_full_name()} ! Accédez à votre espace locataire.")
                        return redirect('portals:tenant_portal')
                    elif user.user_type == 'landlord':
                        messages.success(request, f"Bienvenue {user.get_full_name()} ! Accédez à votre espace bailleur.")
                        return redirect('portals:landlord_portal')
                    elif user.is_superuser or user.is_staff:
                        messages.success(request, f"Bienvenue {user.get_full_name()} ! Accès administrateur.")
                        return redirect('admin:index')
                    else:
                        messages.success(request, f"Bienvenue {user.get_full_name()} !")
                        return redirect('dashboard:index')
                else:
                    messages.error(request, "Votre compte est désactivé. Contactez l'administrateur.")
            else:
                messages.error(request, "Identifiants incorrects. Veuillez vérifier votre nom d'utilisateur et mot de passe.")
        else:
            messages.error(request, "Veuillez saisir vos identifiants.")
    
    return redirect('home')


def logout_view(request):
    """Vue de déconnexion personnalisée"""
    from django.contrib.auth import logout
    
    user_name = request.user.get_full_name() if request.user.is_authenticated else None
    logout(request)
    
    if user_name:
        messages.success(request, f"Au revoir {user_name} ! Vous êtes maintenant déconnecté.")
    else:
        messages.success(request, "Vous êtes maintenant déconnecté.")
    
    return redirect('home')