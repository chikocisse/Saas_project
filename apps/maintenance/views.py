# apps/maintenance/views.py - VERSION COMPLETE
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.urls import reverse
from datetime import timedelta
import json

# Imports des modèles et formulaires
from .models import Intervention, InterventionMedia
from .forms import InterventionForm, InterventionFilterForm, InterventionAssignForm, InterventionCompleteForm
from apps.properties.models import Property
from apps.tenants.models import Tenant

User = get_user_model()


class InterventionsListView(LoginRequiredMixin, ListView):
    """Vue liste des interventions pour les managers"""
    model = Intervention
    template_name = 'maintenance/interventions_list.html'
    context_object_name = 'interventions'
    paginate_by = 20
    
    def dispatch(self, request, *args, **kwargs):
        # Vérifier les permissions manager
        if not request.user.user_type in ['manager', 'accountant']:
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        """Filtrer les interventions selon les paramètres"""
        queryset = Intervention.objects.select_related(
            'bien', 'locataire__user', 'technicien'
        ).order_by('-date_signalement')
        
        # Récupérer les filtres depuis kwargs (pour les URLs avec paramètres)
        status_filter = self.kwargs.get('status') or self.request.GET.get('status')
        priority_filter = self.kwargs.get('priority') or self.request.GET.get('priority')
        
        # Appliquer les filtres
        if status_filter:
            queryset = queryset.filter(statut=status_filter)
        
        if priority_filter:
            queryset = queryset.filter(priorite=priority_filter)
        
        # Autres filtres depuis GET
        type_filter = self.request.GET.get('type')
        if type_filter:
            queryset = queryset.filter(type_intervention=type_filter)
        
        technician_filter = self.request.GET.get('technician')
        if technician_filter:
            queryset = queryset.filter(technicien_id=technician_filter)
        
        property_filter = self.request.GET.get('property')
        if property_filter:
            queryset = queryset.filter(bien_id=property_filter)
        
        # Recherche textuelle
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(titre__icontains=search) |
                Q(description__icontains=search) |
                Q(numero_intervention__icontains=search) |
                Q(bien__name__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Statistiques des interventions
        all_interventions = Intervention.objects.all()
        
        context.update({
            'stats': {
                'total_interventions': all_interventions.count(),
                'pending_interventions': all_interventions.filter(statut__in=['signale', 'assigne']).count(),
                'in_progress_interventions': all_interventions.filter(statut='en_cours').count(),
                'completed_interventions': all_interventions.filter(statut='complete').count(),
                'urgent_interventions': all_interventions.filter(
                    priorite='urgente',
                    statut__in=['signale', 'assigne', 'en_cours']
                ).count(),
                'avg_satisfaction': all_interventions.filter(
                    satisfaction_locataire__isnull=False
                ).aggregate(avg=Avg('satisfaction_locataire'))['avg'] or 0,
            },
            
            # Données pour les filtres
            'technicians': User.objects.filter(
                user_type='technicien',
                is_active=True
            ),
            'properties': Property.objects.all()[:50],  # Limiter pour performance
            
            # Filtres actifs
            'current_filters': {
                'status': self.kwargs.get('status') or self.request.GET.get('status'),
                'priority': self.kwargs.get('priority') or self.request.GET.get('priority'),
                'type': self.request.GET.get('type'),
                'technician': self.request.GET.get('technician'),
                'property': self.request.GET.get('property'),
                'search': self.request.GET.get('search'),
            }
        })
        
        return context


class InterventionCreateView(LoginRequiredMixin, CreateView):
    """Vue pour créer une nouvelle intervention avec le nouveau formulaire"""
    model = Intervention
    form_class = InterventionForm
    template_name = 'maintenance/intervention_form.html'
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.user_type in ['manager', 'accountant']:
            messages.error(request, "Vous n'avez pas l'autorisation de créer des interventions.")
            return redirect('maintenance:interventions_list')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'edit_mode': False,
            'title': 'Nouvelle intervention',
        })
        return context
    
    def form_valid(self, form):
        # Définir les champs automatiques
        intervention = form.save(commit=False)
        
        # Date de signalement
        intervention.date_signalement = timezone.now()
        
        # Si un technicien est assigné, définir les dates appropriées
        if intervention.technicien:
            intervention.statut = 'assigne'
            intervention.date_assignation = timezone.now()
        else:
            intervention.statut = 'signale'
        
        # Générer le numéro d'intervention
        if not intervention.numero_intervention:
            from apps.core.utils import generate_unique_reference
            intervention.numero_intervention = generate_unique_reference('INT')
        
        intervention.save()
        
        messages.success(
            self.request, 
            f'Intervention "{intervention.titre}" créée avec succès!'
        )
        
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('maintenance:intervention_detail', kwargs={'intervention_id': self.object.id})


class InterventionUpdateView(LoginRequiredMixin, UpdateView):
    """Vue pour modifier une intervention avec le nouveau formulaire"""
    model = Intervention
    form_class = InterventionForm
    template_name = 'maintenance/intervention_form.html'
    pk_url_kwarg = 'intervention_id'
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.user_type in ['manager', 'accountant']:
            messages.error(request, "Vous n'avez pas l'autorisation de modifier cette intervention.")
            return redirect('maintenance:intervention_detail', intervention_id=self.kwargs['intervention_id'])
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'edit_mode': True,
            'title': f'Modifier l\'intervention - {self.object.titre}',
            'intervention': self.object,  # Pour la compatibilité avec le template
        })
        return context
    
    def form_valid(self, form):
        # Logique pour la mise à jour
        intervention = form.save(commit=False)
        
        # Si on assigne un technicien pour la première fois
        if (intervention.technicien and 
            form.initial.get('technicien') != intervention.technicien.id and
            intervention.statut == 'signale'):
            intervention.statut = 'assigne'
            intervention.date_assignation = timezone.now()
        
        intervention.save()
        
        messages.success(
            self.request, 
            f'Intervention "{intervention.titre}" mise à jour avec succès!'
        )
        
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('maintenance:intervention_detail', kwargs={'intervention_id': self.object.id})


# === VUES EXISTANTES (détail, actions, etc.) ===

@login_required
def intervention_detail_view(request, intervention_id):
    """Vue détail d'une intervention"""
    intervention = get_object_or_404(Intervention, id=intervention_id)
    
    # Vérifier les permissions
    if not request.user.user_type in ['manager', 'accountant']:
        messages.error(request, "Vous n'avez pas accès à cette intervention")
        return redirect('maintenance:interventions_list')
    
    # Récupérer les médias associés
    medias = intervention.medias.all().order_by('type_media', '-date_upload')
    
    # Timeline des actions (simplifiée pour l'instant)
    timeline = []
    if intervention.date_signalement:
        timeline.append({
            'date': intervention.date_signalement,
            'action': 'Intervention signalée',
            'user': intervention.locataire.user.get_full_name() if intervention.locataire else 'Système',
            'icon': 'fas fa-exclamation-circle',
            'color': 'red'
        })
    
    if intervention.date_assignation and intervention.technicien:
        timeline.append({
            'date': intervention.date_assignation,
            'action': f'Assignée à {intervention.technicien.get_full_name()}',
            'user': 'Manager',
            'icon': 'fas fa-user-plus',
            'color': 'blue'
        })
    
    if intervention.date_debut:
        timeline.append({
            'date': intervention.date_debut,
            'action': 'Intervention démarrée',
            'user': intervention.technicien.get_full_name() if intervention.technicien else 'Technicien',
            'icon': 'fas fa-play',
            'color': 'orange'
        })
    
    if intervention.date_fin:
        timeline.append({
            'date': intervention.date_fin,
            'action': 'Intervention terminée',
            'user': intervention.technicien.get_full_name() if intervention.technicien else 'Technicien',
            'icon': 'fas fa-check',
            'color': 'green'
        })
    
    # Trier la timeline par date
    timeline.sort(key=lambda x: x['date'])
    
    context = {
        'intervention': intervention,
        'medias': medias,
        'timeline': timeline,
        'can_edit': True,
        'can_assign': intervention.statut in ['signale'],
        'can_start': intervention.statut == 'assigne',
        'can_complete': intervention.statut == 'en_cours',
    }
    
    return render(request, 'maintenance/intervention_detail.html', context)


@login_required
@require_http_methods(["POST"])
def intervention_assign_view(request, intervention_id):
    """Assigner une intervention à un technicien"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    intervention = get_object_or_404(Intervention, id=intervention_id)
    technicien_id = request.POST.get('technicien_id')
    
    if not technicien_id:
        return JsonResponse({'success': False, 'error': 'ID technicien requis'})
    
    try:
        technicien = get_object_or_404(User, 
            id=technicien_id,
            user_type='technicien',
            is_active=True
        )
        
        intervention.technicien = technicien
        intervention.statut = 'assigne'
        intervention.date_assignation = timezone.now()
        intervention.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Intervention assignée à {technicien.get_full_name()}',
            'technician_name': technicien.get_full_name(),
            'new_status': 'assigne'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_start_view(request, intervention_id):
    """Démarrer une intervention"""
    intervention = get_object_or_404(Intervention, id=intervention_id)
    
    # Vérifier les permissions
    if not (request.user.user_type in ['manager', 'accountant'] or 
            (intervention.technicien and intervention.technicien == request.user)):
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    if intervention.statut != 'assigne':
        return JsonResponse({'success': False, 'error': 'Cette intervention ne peut pas être démarrée'})
    
    try:
        intervention.statut = 'en_cours'
        intervention.date_debut = timezone.now()
        intervention.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Intervention démarrée',
            'new_status': 'en_cours'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_complete_view(request, intervention_id):
    """Terminer une intervention"""
    intervention = get_object_or_404(Intervention, id=intervention_id)
    
    # Vérifier les permissions
    if not (request.user.user_type in ['manager', 'accountant'] or 
            (intervention.technicien and intervention.technicien == request.user)):
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    if intervention.statut != 'en_cours':
        return JsonResponse({'success': False, 'error': 'Cette intervention ne peut pas être terminée'})
    
    try:
        commentaire = request.POST.get('commentaire_technicien', '')
        cout_reel = request.POST.get('cout_reel')
        
        intervention.statut = 'complete'
        intervention.date_fin = timezone.now()
        if commentaire:
            intervention.commentaire_technicien = commentaire
        if cout_reel:
            intervention.cout_reel = float(cout_reel)
        
        intervention.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Intervention terminée avec succès!',
            'new_status': 'complete'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_upload_media_view(request, intervention_id):
    """Upload de médias pour une intervention"""
    intervention = get_object_or_404(Intervention, id=intervention_id)
    
    # Vérifier les permissions
    if not (request.user.user_type in ['manager', 'accountant'] or 
            (intervention.technicien and intervention.technicien == request.user)):
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        file = request.FILES.get('file')
        type_media = request.POST.get('type_media', 'autre')
        description = request.POST.get('description', '')
        
        if not file:
            return JsonResponse({'success': False, 'error': 'Aucun fichier fourni'})
        
        # Créer le média
        media = InterventionMedia.objects.create(
            intervention=intervention,
            type_media=type_media,
            fichier=file,
            description=description,
            uploaded_by=request.user
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Fichier uploadé avec succès!',
            'media_id': media.id,
            'file_url': media.fichier.url if media.fichier else None
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def intervention_delete_view(request, intervention_id):
    """Supprimer une intervention"""
    intervention = get_object_or_404(Intervention, id=intervention_id)
    
    if not request.user.user_type in ['manager', 'accountant']:
        messages.error(request, "Vous n'avez pas l'autorisation de supprimer des interventions.")
        return redirect('maintenance:intervention_detail', intervention_id=intervention.id)
    
    if request.method == 'POST':
        intervention_title = intervention.titre
        intervention.delete()
        messages.success(request, f'Intervention "{intervention_title}" supprimée avec succès')
        return redirect('maintenance:interventions_list')
    
    context = {
        'intervention': intervention,
    }
    
    return render(request, 'maintenance/intervention_confirm_delete.html', context)


# === VUES API ===

@login_required
def interventions_stats_api(request):
    """API pour les statistiques des interventions"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission refusée'}, status=403)
    
    try:
        # Statistiques générales
        stats = {
            'total': Intervention.objects.count(),
            'pending': Intervention.objects.filter(statut__in=['signale', 'assigne']).count(),
            'in_progress': Intervention.objects.filter(statut='en_cours').count(),
            'completed': Intervention.objects.filter(statut='complete').count(),
            'urgent': Intervention.objects.filter(
                priorite='urgente',
                statut__in=['signale', 'assigne', 'en_cours']
            ).count(),
        }
        
        # Statistiques par technicien
        technician_stats = list(Intervention.objects.filter(
            technicien__isnull=False
        ).values(
            'technicien__first_name', 'technicien__last_name'
        ).annotate(
            total=Count('id'),
            completed=Count('id', filter=Q(statut='complete'))
        ))
        
        # Statistiques par type
        type_stats = list(Intervention.objects.values('type_intervention').annotate(
            count=Count('id')
        ).order_by('-count'))
        
        return JsonResponse({
            'success': True,
            'stats': stats,
            'technician_stats': technician_stats,
            'type_stats': type_stats,
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def intervention_calendar_api(request):
    """API pour le calendrier des interventions"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission refusée'}, status=403)
    
    start_date = request.GET.get('start')
    end_date = request.GET.get('end')
    
    interventions_query = Intervention.objects.select_related('technicien', 'bien')
    
    if start_date and end_date:
        interventions_query = interventions_query.filter(
            date_signalement__date__range=[start_date, end_date]
        )
    
    events = []
    for intervention in interventions_query:
        # Couleurs selon le statut
        color_map = {
            'signale': '#EF4444',      # Rouge
            'assigne': '#3B82F6',      # Bleu
            'en_cours': '#F59E0B',     # Orange
            'complete': '#10B981',     # Vert
            'annule': '#6B7280',       # Gris
        }
        
        events.append({
            'id': intervention.id,
            'title': f"{intervention.titre} - {intervention.bien.name}",
            'start': intervention.date_signalement.isoformat(),
            'end': (intervention.date_fin or intervention.date_signalement).isoformat(),
            'color': color_map.get(intervention.statut, '#6B7280'),
            'extendedProps': {
                'status': intervention.statut,
                'priority': intervention.priorite,
                'technician': intervention.technicien.get_full_name() if intervention.technicien else 'Non assigné',
                'property': intervention.bien.name,
                'type': intervention.type_intervention,
            }
        })
    
    return JsonResponse(events, safe=False)