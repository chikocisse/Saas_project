# apps/employees/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.db.models import Count, Q, Avg
from django.utils import timezone
from django.contrib.auth import get_user_model
from datetime import timedelta, datetime
import base64
from .models import Task, TaskMedia
from apps.maintenance.models import Intervention, InterventionMedia
from django.views.decorators.csrf import csrf_exempt

from apps.maintenance.models import Intervention
from .forms import TaskForm
from django.urls import reverse, reverse_lazy
from django.core.paginator import Paginator

from .models import Employee, Task
from apps.properties.models import Property

User = get_user_model()


@login_required
def employees_list_view(request):
    """Liste des employés"""
    if not request.user.user_type in ['manager', 'accountant']:
        return redirect('dashboard:index')
    
    employees = Employee.objects.select_related('user').filter(statut='actif')
    
    context = {
        'employees': employees,
        'total_employees': employees.count(),
        'available_employees': employees.filter(is_available=True).count(),
    }
    
    return render(request, 'employees/list.html', context)


class TasksListView(LoginRequiredMixin, ListView):
    """Vue principale de gestion des tâches ET interventions"""
    model = Task
    template_name = 'employees/tasks.html'
    context_object_name = 'tasks'
    paginate_by = 20
    
    def dispatch(self, request, *args, **kwargs):
        # Vérifier les permissions
        if not request.user.user_type in ['manager', 'accountant', 'agent_terrain', 'technicien']:
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        """Filtrer les tâches selon le rôle de l'utilisateur"""
        queryset = Task.objects.select_related(
            'assigne_a', 'bien', 'cree_par'
        ).order_by('-date_prevue')
        
        # Si employé, ne voir que ses tâches
        if self.request.user.user_type in ['agent_terrain', 'technicien']:
            queryset = queryset.filter(assigne_a=self.request.user)
        
        # Filtres depuis les paramètres GET
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(statut=status_filter)
        
        priority_filter = self.request.GET.get('priority')
        if priority_filter:
            queryset = queryset.filter(priorite=priority_filter)
        
        type_filter = self.request.GET.get('type')
        if type_filter:
            queryset = queryset.filter(type_tache=type_filter)
        
        employee_filter = self.request.GET.get('employee')
        if employee_filter:
            queryset = queryset.filter(assigne_a_id=employee_filter)
        
        # Filtre par période
        period = self.request.GET.get('period', 'week')
        today = timezone.now().date()
        
        if period == 'today':
            queryset = queryset.filter(date_prevue__date=today)
        elif period == 'week':
            start_week = today - timedelta(days=today.weekday())
            end_week = start_week + timedelta(days=6)
            queryset = queryset.filter(date_prevue__date__range=[start_week, end_week])
        elif period == 'month':
            start_month = today.replace(day=1)
            if today.month == 12:
                end_month = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                end_month = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
            queryset = queryset.filter(date_prevue__date__range=[start_month, end_month])
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Statistiques des tâches
        all_tasks = Task.objects.all()
        if self.request.user.user_type in ['agent_terrain', 'technicien']:
            all_tasks = all_tasks.filter(assigne_a=self.request.user)
        
        # ✅ AJOUT : Récupérer les interventions
        from apps.maintenance.models import Intervention
        
        interventions_queryset = Intervention.objects.select_related(
            'bien', 'locataire__user', 'technicien'
        ).order_by('-date_signalement')
        
        # Appliquer les mêmes filtres de permission
        if self.request.user.user_type in ['agent_terrain', 'technicien']:
            interventions_queryset = interventions_queryset.filter(technicien=self.request.user)
        elif not self.request.user.user_type in ['manager', 'accountant']:
            interventions_queryset = interventions_queryset.none()
        
        # Filtrer par période (même logique que les tâches)
        period = self.request.GET.get('period', 'week')
        today = timezone.now().date()
        
        if period == 'today':
            interventions_queryset = interventions_queryset.filter(date_signalement__date=today)
        elif period == 'week':
            start_week = today - timedelta(days=today.weekday())
            end_week = start_week + timedelta(days=6)
            interventions_queryset = interventions_queryset.filter(date_signalement__date__range=[start_week, end_week])
        elif period == 'month':
            start_month = today.replace(day=1)
            if today.month == 12:
                end_month = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                end_month = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
            interventions_queryset = interventions_queryset.filter(date_signalement__date__range=[start_month, end_month])
        
        # Limiter le nombre d'interventions pour les performances
        interventions = interventions_queryset[:20]
        
        context.update({
            # Statistiques des tâches
            'stats': {
                'total_tasks': all_tasks.count(),
                'pending_tasks': all_tasks.filter(statut='planifie').count(),
                'in_progress_tasks': all_tasks.filter(statut='en_cours').count(),
                'completed_tasks': all_tasks.filter(statut='complete').count(),
                'overdue_tasks': all_tasks.filter(
                    statut__in=['planifie', 'en_cours'],
                    date_prevue__lt=timezone.now()
                ).count(),
            },
            
            # ✅ AJOUT : Interventions dans le contexte
            'interventions': interventions,
            
            # Données pour les filtres
            'employees': User.objects.filter(
                user_type__in=['agent_terrain', 'technicien'],
                is_active=True
            ) if self.request.user.user_type in ['manager', 'accountant'] else None,
            
            'task_types': Task._meta.get_field('type_tache').choices,
            'priorities': Task._meta.get_field('priorite').choices,
            'statuses': Task._meta.get_field('statut').choices,
            
            # Filtres actifs
            'current_filters': {
                'status': self.request.GET.get('status'),
                'priority': self.request.GET.get('priority'),
                'type': self.request.GET.get('type'),
                'employee': self.request.GET.get('employee'),
                'period': self.request.GET.get('period', 'week'),
            }
        })
        
        return context


@login_required
def task_detail_view(request, task_id):
    """Détail d'une tâche"""
    task = get_object_or_404(Task, id=task_id)
    
    # Vérifier les permissions
    if (request.user.user_type in ['agent_terrain', 'technicien'] and 
        task.assigne_a != request.user):
        messages.error(request, "Vous n'avez pas accès à cette tâche")
        return redirect('employees:tasks')
    
    context = {
        'task': task,
        'can_edit': request.user.user_type in ['manager', 'accountant'] or task.assigne_a == request.user,
    }
    
    return render(request, 'employees/task_detail.html', context)


@login_required
@require_http_methods(["POST"])
def task_start(request, task_id):
    """Démarrer une tâche"""
    task = get_object_or_404(Task, id=task_id)
    
    # Vérifier que l'utilisateur peut démarrer cette tâche
    if task.assigne_a != request.user and request.user.user_type not in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    if task.statut != 'planifie':
        return JsonResponse({'success': False, 'error': 'Cette tâche ne peut pas être démarrée'})
    
    try:
        task.start_task()
        return JsonResponse({
            'success': True,
            'message': f'Tâche "{task.titre}" démarrée',
            'new_status': 'en_cours'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def task_complete(request, task_id):
    """Terminer une tâche"""
    task = get_object_or_404(Task, id=task_id)
    
    # Vérifier que l'utilisateur peut terminer cette tâche
    if task.assigne_a != request.user and request.user.user_type not in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    if task.statut not in ['planifie', 'en_cours']:
        return JsonResponse({'success': False, 'error': 'Cette tâche ne peut pas être terminée'})
    
    try:
        commentaire = request.POST.get('commentaire', '')
        temps_passe = request.POST.get('temps_passe')
        
        task.complete_task(
            commentaire=commentaire,
            temps_passe=int(temps_passe) if temps_passe else None
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Tâche "{task.titre}" terminée avec succès!',
            'new_status': 'complete'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def planning_view(request):
    """Vue planning/calendrier des tâches"""
    if not request.user.user_type in ['manager', 'accountant', 'agent_terrain', 'technicien']:
        return redirect('dashboard:index')
    
    # Récupérer les tâches pour le calendrier
    tasks_query = Task.objects.select_related('assigne_a', 'bien')
    
    # Si employé, ne voir que ses tâches
    if request.user.user_type in ['agent_terrain', 'technicien']:
        tasks_query = tasks_query.filter(assigne_a=request.user)
    
    # Filtrer par période (semaine courante par défaut)
    today = timezone.now().date()
    start_week = today - timedelta(days=today.weekday())
    end_week = start_week + timedelta(days=6)
    
    tasks = tasks_query.filter(
        date_prevue__date__range=[start_week, end_week]
    ).order_by('date_prevue')
    
    # Organiser par jour
    planning_data = {}
    for i in range(7):
        day = start_week + timedelta(days=i)
        planning_data[day] = {
            'date': day,
            'tasks': tasks.filter(date_prevue__date=day)
        }
    
    context = {
        'planning_data': planning_data,
        'current_week_start': start_week,
        'current_week_end': end_week,
        'today': today,
    }
    
    return render(request, 'employees/planning.html', context)


@login_required
def tasks_calendar_api(request):
    """API pour récupérer les tâches au format calendrier"""
    if not request.user.user_type in ['manager', 'accountant', 'agent_terrain', 'technicien']:
        return JsonResponse({'error': 'Permission refusée'}, status=403)
    
    start_date = request.GET.get('start')
    end_date = request.GET.get('end')
    
    tasks_query = Task.objects.select_related('assigne_a', 'bien')
    
    # Si employé, ne voir que ses tâches
    if request.user.user_type in ['agent_terrain', 'technicien']:
        tasks_query = tasks_query.filter(assigne_a=request.user)
    
    if start_date and end_date:
        tasks_query = tasks_query.filter(
            date_prevue__date__range=[start_date, end_date]
        )
    
    events = []
    for task in tasks_query:
        # Couleurs selon le statut
        color_map = {
            'planifie': '#3B82F6',    # Bleu
            'en_cours': '#F59E0B',    # Orange
            'complete': '#10B981',    # Vert
            'annule': '#EF4444',      # Rouge
        }
        
        events.append({
            'id': task.id,
            'title': task.titre,
            'start': task.date_prevue.isoformat(),
            'end': (task.date_prevue + timedelta(minutes=task.duree_estimee or 60)).isoformat(),
            'color': color_map.get(task.statut, '#6B7280'),
            'extendedProps': {
                'status': task.statut,
                'priority': task.priorite,
                'employee': task.assigne_a.get_full_name(),
                'property': task.bien.name if task.bien else None,
                'type': task.type_tache,
            }
        })
    
    return JsonResponse(events, safe=False)


@login_required
def task_stats_api(request):
    """API pour les statistiques des tâches"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission refusée'}, status=403)
    
    # Statistiques par employé
    employee_stats = Task.objects.values(
        'assigne_a__first_name', 'assigne_a__last_name'
    ).annotate(
        total=Count('id'),
        completed=Count('id', filter=Q(statut='complete')),
        pending=Count('id', filter=Q(statut='planifie')),
        in_progress=Count('id', filter=Q(statut='en_cours'))
    )
    
    # Statistiques par type de tâche
    type_stats = Task.objects.values('type_tache').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Performance cette semaine
    today = timezone.now().date()
    start_week = today - timedelta(days=today.weekday())
    end_week = start_week + timedelta(days=6)
    
    weekly_performance = Task.objects.filter(
        date_prevue__date__range=[start_week, end_week]
    ).aggregate(
        planned=Count('id'),
        completed=Count('id', filter=Q(statut='complete')),
        completion_rate=Avg('duree_reelle')
    )
    
    return JsonResponse({
        'employee_stats': list(employee_stats),
        'type_stats': list(type_stats),
        'weekly_performance': weekly_performance,
    })


# ============ VUES SUPPLÉMENTAIRES MANQUANTES ============

@login_required
def tasks_management_view(request):
    """Vue de gestion des tâches - redirection vers la liste"""
    return redirect('employees:tasks')


@login_required
def employee_detail_view(request, employee_id):
    """Détail d'un employé"""
    employee = get_object_or_404(Employee, id=employee_id)
    
    if not request.user.user_type in ['manager', 'accountant']:
        return redirect('dashboard:index')
    
    # Statistiques de l'employé
    stats = {
        'total_tasks': Task.objects.filter(assigne_a=employee.user).count(),
        'completed_tasks': Task.objects.filter(assigne_a=employee.user, statut='complete').count(),
        'pending_tasks': Task.objects.filter(assigne_a=employee.user, statut='planifie').count(),
        'in_progress_tasks': Task.objects.filter(assigne_a=employee.user, statut='en_cours').count(),
    }
    
    # Tâches récentes
    recent_tasks = Task.objects.filter(
        assigne_a=employee.user
    ).order_by('-date_prevue')[:10]
    
    context = {
        'employee': employee,
        'stats': stats,
        'recent_tasks': recent_tasks,
    }
    
    return render(request, 'employees/employee_detail.html', context)


@login_required
def task_create_view(request):
    """Créer une nouvelle tâche"""
    if not request.user.user_type in ['manager', 'accountant']:
        messages.error(request, "Vous n'avez pas l'autorisation de créer des tâches.")
        return redirect('employees:tasks')
    
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            titre = request.POST.get('titre')
            description = request.POST.get('description', '')
            type_tache = request.POST.get('type_tache')
            priorite = request.POST.get('priorite', 'normale')
            bien_id = request.POST.get('bien_id') or None
            assigne_a_id = request.POST.get('assigne_a_id')
            date_prevue = request.POST.get('date_prevue')
            duree_estimee = request.POST.get('duree_estimee') or None
            
            # Validation basique
            if not all([titre, type_tache, assigne_a_id, date_prevue]):
                messages.error(request, "Tous les champs obligatoires doivent être remplis")
                return redirect('employees:task_create')
            
            # Vérifier que l'employé existe
            employe = get_object_or_404(User, 
                id=assigne_a_id, 
                user_type__in=['agent_terrain', 'technicien'],
                is_active=True
            )
            
            # Vérifier que le bien existe (si spécifié)
            bien = None
            if bien_id:
                bien = get_object_or_404(Property, id=bien_id)
            
            # Créer la tâche
            task = Task.objects.create(
                titre=titre,
                description=description,
                type_tache=type_tache,
                priorite=priorite,
                bien=bien,
                assigne_a=employe,
                date_prevue=date_prevue,
                duree_estimee=int(duree_estimee) if duree_estimee else None,
                cree_par=request.user,
                statut='planifie'
            )
            
            messages.success(request, f'Tâche "{titre}" créée et assignée à {employe.get_full_name()}')
            return redirect('employees:task_detail', task_id=task.id)
            
        except Exception as e:
            messages.error(request, f'Erreur lors de la création de la tâche: {str(e)}')
            return redirect('employees:task_create')
    
    # GET request - Afficher le formulaire
    employees = User.objects.filter(
        user_type__in=['agent_terrain', 'technicien'],
        is_active=True
    )
    properties = Property.objects.all()
    
    context = {
        'employees': employees,
        'properties': properties,
        'task_types': Task._meta.get_field('type_tache').choices,
        'priorities': Task._meta.get_field('priorite').choices,
    }
    
    return render(request, 'employees/task_create.html', context)


@login_required
def task_edit_view(request, task_id):
    """Modifier une tâche"""
    task = get_object_or_404(Task, id=task_id)
    
    # Vérifier les permissions
    if not (request.user.user_type in ['manager', 'accountant'] or task.assigne_a == request.user):
        messages.error(request, "Vous n'avez pas l'autorisation de modifier cette tâche.")
        return redirect('employees:task_detail', task_id=task.id)
    
    if request.method == 'POST':
        try:
            # Mettre à jour les champs modifiables
            task.titre = request.POST.get('titre', task.titre)
            task.description = request.POST.get('description', task.description)
            task.priorite = request.POST.get('priorite', task.priorite)
            
            # Seuls les managers peuvent modifier l'assignation
            if request.user.user_type in ['manager', 'accountant']:
                assigne_a_id = request.POST.get('assigne_a_id')
                if assigne_a_id:
                    employe = get_object_or_404(User, 
                        id=assigne_a_id, 
                        user_type__in=['agent_terrain', 'technicien'],
                        is_active=True
                    )
                    task.assigne_a = employe
                
                date_prevue = request.POST.get('date_prevue')
                if date_prevue:
                    task.date_prevue = date_prevue
            
            task.save()
            messages.success(request, 'Tâche mise à jour avec succès')
            return redirect('employees:task_detail', task_id=task.id)
            
        except Exception as e:
            messages.error(request, f'Erreur lors de la mise à jour: {str(e)}')
    
    # GET request - Afficher le formulaire
    employees = User.objects.filter(
        user_type__in=['agent_terrain', 'technicien'],
        is_active=True
    ) if request.user.user_type in ['manager', 'accountant'] else None
    
    context = {
        'task': task,
        'employees': employees,
        'task_types': Task._meta.get_field('type_tache').choices,
        'priorities': Task._meta.get_field('priorite').choices,
        'can_edit_assignment': request.user.user_type in ['manager', 'accountant'],
    }
    
    return render(request, 'employees/task_edit.html', context)


@login_required
def task_delete_view(request, task_id):
    """Supprimer une tâche"""
    task = get_object_or_404(Task, id=task_id)
    
    if not request.user.user_type in ['manager', 'accountant']:
        messages.error(request, "Vous n'avez pas l'autorisation de supprimer des tâches.")
        return redirect('employees:task_detail', task_id=task.id)
    
    if request.method == 'POST':
        task_title = task.titre
        task.delete()
        messages.success(request, f'Tâche "{task_title}" supprimée avec succès')
        return redirect('employees:tasks')
    
    context = {
        'task': task,
    }
    
    return render(request, 'employees/task_confirm_delete.html', context)


# ============ VUES AJAX/API ============

@login_required
@require_http_methods(["POST"])
def task_assign_view(request, task_id):
    """Assigner une tâche à un employé (AJAX)"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    task = get_object_or_404(Task, id=task_id)
    employee_id = request.POST.get('employee_id')
    
    if not employee_id:
        return JsonResponse({'success': False, 'error': 'ID employé requis'})
    
    try:
        employee = get_object_or_404(User, 
            id=employee_id,
            user_type__in=['agent_terrain', 'technicien'],
            is_active=True
        )
        
        task.assigne_a = employee
        task.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Tâche assignée à {employee.get_full_name()}',
            'employee_name': employee.get_full_name()
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def employee_workload_api(request, employee_id):
    """API pour la charge de travail d'un employé"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission refusée'}, status=403)
    
    try:
        employee = get_object_or_404(User, id=employee_id)
        
        # Charge de travail actuelle
        workload = {
            'planned_tasks': Task.objects.filter(
                assigne_a=employee, 
                statut='planifie'
            ).count(),
            'in_progress_tasks': Task.objects.filter(
                assigne_a=employee, 
                statut='en_cours'
            ).count(),
            'completed_today': Task.objects.filter(
                assigne_a=employee,
                statut='complete',
                date_fin__date=timezone.now().date()
            ).count(),
        }
        
        # Tâches de la semaine
        today = timezone.now().date()
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        
        weekly_tasks = Task.objects.filter(
            assigne_a=employee,
            date_prevue__date__range=[start_week, end_week]
        ).count()
        
        workload['weekly_tasks'] = weekly_tasks
        workload['availability_status'] = 'available' if workload['planned_tasks'] + workload['in_progress_tasks'] < 5 else 'busy'
        
        return JsonResponse({
            'success': True,
            'workload': workload
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# ============ VUES POUR LES TEMPLATES ============

@login_required
def employees_dashboard_view(request):
    """Dashboard spécialisé pour les employés"""
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return redirect('dashboard:index')
    
    # Tâches de l'employé connecté
    my_tasks = Task.objects.filter(assigne_a=request.user)
    
    # Statistiques personnelles
    stats = {
        'pending_tasks': my_tasks.filter(statut='planifie').count(),
        'in_progress_tasks': my_tasks.filter(statut='en_cours').count(),
        'completed_today': my_tasks.filter(
            statut='complete',
            date_fin__date=timezone.now().date()
        ).count(),
        'overdue_tasks': my_tasks.filter(
            statut__in=['planifie', 'en_cours'],
            date_prevue__lt=timezone.now()
        ).count(),
    }
    
    # Tâches du jour
    today_tasks = my_tasks.filter(
        date_prevue__date=timezone.now().date()
    ).order_by('date_prevue')
    
    # Prochaines tâches
    upcoming_tasks = my_tasks.filter(
        date_prevue__date__gt=timezone.now().date(),
        statut='planifie'
    ).order_by('date_prevue')[:5]
    
    context = {
        'stats': stats,
        'today_tasks': today_tasks,
        'upcoming_tasks': upcoming_tasks,
    }
    
    return render(request, 'employees/employee_dashboard.html', context)


# --- Task Create / Edit Views ---

class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = 'employees/task_form.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.user_type not in ['manager', 'accountant']:
            return redirect('employees:tasks')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.cree_par = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        messages.success(self.request, "Tâche créée avec succès.")
        return reverse('employees:tasks')


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = 'employees/task_form.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.user_type not in ['manager', 'accountant']:
            return redirect('employees:tasks')
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        messages.success(self.request, "Tâche mise à jour avec succès.")
        return reverse('employees:tasks')


@login_required
def tasks_and_interventions_view(request):
    today = timezone.now().date()

    # 📅 Filtres GET
    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    type_ = request.GET.get('type', '')
    employee_id = request.GET.get('employee', '')
    period = request.GET.get('period', '')

    # 📋 QuerySet de tâches
    tasks = Task.objects.select_related('assigne_a').all()

    if status:
        tasks = tasks.filter(statut=status)
    if priority:
        tasks = tasks.filter(priorite=priority)
    if employee_id:
        tasks = tasks.filter(assigne_a__id=employee_id)
    if period:
        if period == 'today':
            tasks = tasks.filter(date_prevue__date=today)
        elif period == 'week':
            start_week = today - timedelta(days=today.weekday())
            end_week = start_week + timedelta(days=6)
            tasks = tasks.filter(date_prevue__date__range=[start_week, end_week])
        elif period == 'month':
            tasks = tasks.filter(date_prevue__month=today.month)

    # 🛠 QuerySet des interventions
    interventions = Intervention.objects.select_related('bien', 'technicien').all()

    if status:
        interventions = interventions.filter(statut=status)
    if priority:
        interventions = interventions.filter(priorite=priority)
    if type_:
        interventions = interventions.filter(type_intervention=type_)
    if employee_id:
        interventions = interventions.filter(technicien__id=employee_id)
    if period:
        if period == 'today':
            interventions = interventions.filter(date_signalement__date=today)
        elif period == 'week':
            start_week = today - timedelta(days=today.weekday())
            end_week = start_week + timedelta(days=6)
            interventions = interventions.filter(date_signalement__date__range=[start_week, end_week])
        elif period == 'month':
            interventions = interventions.filter(date_signalement__month=today.month)

    # 🧠 Stats globales
    stats = {
        'total_tasks': Task.objects.count(),
        'pending_tasks': Task.objects.filter(statut='planifiee').count(),
        'in_progress_tasks': Task.objects.filter(statut='en_cours').count(),
        'completed_tasks': Task.objects.filter(statut='terminee').count(),
        'overdue_tasks': Task.objects.filter(date_prevue__lt=timezone.now(), statut__in=['planifiee', 'en_cours']).count(),
    }

    # Interventions: types et priorités
    intervention_types = Intervention._meta.get_field('type_intervention').choices
    priorities = Intervention._meta.get_field('priorite').choices

    employees = User.objects.filter(user_type='technicien', is_active=True)

    context = {
        'tasks': tasks,
        'interventions': interventions,
        'employees': employees,
        'intervention_types': intervention_types,
        'stats': stats,
        'current_filters': {
            'status': status,
            'priority': priority,
            'type': type_,
            'employee': employee_id,
            'period': period,
        },
    }
    return render(request, 'employees/tasks.html', context)



@login_required
def employee_dashboard_mobile(request):
    """Dashboard mobile pour employés - PWA optimisé"""
    # Vérifier que c'est bien un employé
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return redirect('dashboard:index')
    
    # Tâches du jour
    today = timezone.now().date()
    today_tasks = Task.objects.filter(
        assigne_a=request.user,
        date_prevue__date=today
    ).order_by('priorite', 'date_prevue')
    
    # Interventions assignées
    my_interventions = Intervention.objects.filter(
        technicien=request.user,
        statut__in=['assigne', 'en_cours']
    ).order_by('priorite', 'date_signalement')
    
    # Statistiques rapides
    stats = {
        'tasks_today': today_tasks.count(),
        'tasks_pending': today_tasks.filter(statut='planifie').count(),
        'tasks_in_progress': today_tasks.filter(statut='en_cours').count(),
        'interventions_assigned': my_interventions.count(),
        'urgent_items': (
            today_tasks.filter(priorite='urgente').count() + 
            my_interventions.filter(priorite='urgente').count()
        )
    }
    
    # Prochaines tâches (7 jours)
    next_week = today + timedelta(days=7)
    upcoming_tasks = Task.objects.filter(
        assigne_a=request.user,
        date_prevue__date__range=[today + timedelta(days=1), next_week],
        statut='planifie'
    ).order_by('date_prevue')[:5]
    
    # Check si c'est une requête mobile (garde la logique pour future utilisation)
    is_mobile = request.META.get('HTTP_USER_AGENT', '').lower()
    is_mobile_device = any(device in is_mobile for device in ['mobile', 'android', 'iphone'])
    
    context = {
        'today_tasks': today_tasks,
        'my_interventions': my_interventions,
        'upcoming_tasks': upcoming_tasks,
        'stats': stats,
        'is_mobile': is_mobile_device,
        'employee_name': request.user.get_full_name(),
        'current_time': timezone.now(),
    }
    
    # Utiliser le template mobile pour tous les appareils
    template = 'employees/mobile/dashboard.html'
    return render(request, template, context)

@login_required
def my_tasks_mobile(request):
    """Liste des tâches de l'employé - Vue mobile"""
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return redirect('dashboard:index')
    
    # Filtres
    status_filter = request.GET.get('status', 'all')
    period_filter = request.GET.get('period', 'today')
    
    # Base queryset
    tasks = Task.objects.filter(assigne_a=request.user).order_by('-date_prevue')
    
    # Filtrage par statut
    if status_filter != 'all':
        tasks = tasks.filter(statut=status_filter)
    
    # Filtrage par période
    today = timezone.now().date()
    if period_filter == 'today':
        tasks = tasks.filter(date_prevue__date=today)
    elif period_filter == 'week':
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        tasks = tasks.filter(date_prevue__date__range=[start_week, end_week])
    elif period_filter == 'overdue':
        tasks = tasks.filter(
            date_prevue__lt=timezone.now(),
            statut__in=['planifie', 'en_cours']
        )
    
    # Pagination pour mobile (plus petite)
    from django.core.paginator import Paginator
    paginator = Paginator(tasks, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'current_filters': {
            'status': status_filter,
            'period': period_filter,
        },
        'total_tasks': tasks.count(),
    }
    
    return render(request, 'employees/mobile/tasks_list.html', context)


@login_required
def my_interventions_mobile(request):
    """Liste des interventions de l'employé - Vue mobile"""
    if not request.user.user_type == 'technicien':
        messages.error(request, "Seuls les techniciens peuvent accéder aux interventions")
        return redirect('employees:employee_dashboard_mobile')
    
    # Filtres
    status_filter = request.GET.get('status', 'active')
    
    # Base queryset
    interventions = Intervention.objects.filter(
        technicien=request.user
    ).order_by('-date_signalement')
    
    # Filtrage par statut
    if status_filter == 'active':
        interventions = interventions.filter(statut__in=['assigne', 'en_cours'])
    elif status_filter != 'all':
        interventions = interventions.filter(statut=status_filter)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(interventions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'current_filters': {'status': status_filter},
        'total_interventions': interventions.count(),
    }
    
    return render(request, 'employees/mobile/interventions_list.html', context)


@login_required
def task_detail_mobile(request, task_id):
    """Détail d'une tâche - Vue mobile avec actions"""
    task = get_object_or_404(Task, id=task_id, assigne_a=request.user)
    
    # Médias associés
    medias = task.medias.all().order_by('-created_at')
    
    # Historique simplifié
    history = []
    if task.date_debut:
        history.append({
            'date': task.date_debut,
            'action': 'Tâche démarrée',
            'icon': 'play',
            'color': 'blue'
        })
    if task.date_fin:
        history.append({
            'date': task.date_fin,
            'action': 'Tâche terminée',
            'icon': 'check',
            'color': 'green'
        })
    
    context = {
        'task': task,
        'medias': medias,
        'history': history,
        'can_start': task.statut == 'planifie',
        'can_complete': task.statut == 'en_cours',
        'can_upload': task.statut in ['en_cours', 'complete'],
    }
    
    return render(request, 'employees/mobile/task_detail.html', context)


@login_required
def intervention_detail_mobile(request, intervention_id):
    """Détail d'une intervention - Vue mobile avec actions"""
    intervention = get_object_or_404(
        Intervention, 
        id=intervention_id, 
        technicien=request.user
    )
    
    # Médias associés
    medias = intervention.medias.all().order_by('type_media', '-date_upload')
    
    # Checklist simple (si implémentée)
    checklist_items = getattr(intervention, 'checklist_items', None)
    if checklist_items:
        checklist_items = checklist_items.all().order_by('ordre')
    
    context = {
        'intervention': intervention,
        'medias': medias,
        'checklist_items': checklist_items,
        'can_start': intervention.statut == 'assigne',
        'can_complete': intervention.statut == 'en_cours',
        'can_upload': intervention.statut in ['en_cours', 'complete'],
    }
    
    return render(request, 'employees/mobile/intervention_detail.html', context)


@login_required
@require_http_methods(["POST"])
def task_start_mobile(request, task_id):
    """Démarrer une tâche depuis l'interface mobile"""
    task = get_object_or_404(Task, id=task_id, assigne_a=request.user)
    
    if task.statut != 'planifie':
        return JsonResponse({
            'success': False, 
            'error': 'Cette tâche ne peut pas être démarrée'
        })
    
    try:
        task.start_task()
        return JsonResponse({
            'success': True,
            'message': 'Tâche démarrée avec succès !',
            'new_status': 'en_cours',
            'status_text': 'En cours',
            'status_color': 'orange'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def task_complete_mobile(request, task_id):
    """Terminer une tâche depuis l'interface mobile"""
    task = get_object_or_404(Task, id=task_id, assigne_a=request.user)
    
    if task.statut != 'en_cours':
        return JsonResponse({
            'success': False, 
            'error': 'Cette tâche ne peut pas être terminée'
        })
    
    try:
        commentaire = request.POST.get('commentaire', '').strip()
        
        # Commentaire obligatoire pour certains types de tâches
        if task.type_tache in ['maintenance_preventive', 'etat_lieux'] and not commentaire:
            return JsonResponse({
                'success': False,
                'error': 'Un commentaire est obligatoire pour ce type de tâche'
            })
        
        task.complete_task(commentaire=commentaire)
        
        return JsonResponse({
            'success': True,
            'message': 'Tâche terminée avec succès !',
            'new_status': 'complete',
            'status_text': 'Terminée',
            'status_color': 'green'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_start_mobile(request, intervention_id):
    """Démarrer une intervention depuis l'interface mobile"""
    intervention = get_object_or_404(
        Intervention, 
        id=intervention_id, 
        technicien=request.user
    )
    
    if intervention.statut != 'assigne':
        return JsonResponse({
            'success': False, 
            'error': 'Cette intervention ne peut pas être démarrée'
        })
    
    try:
        intervention.start_intervention()
        return JsonResponse({
            'success': True,
            'message': 'Intervention démarrée !',
            'new_status': 'en_cours',
            'status_text': 'En cours',
            'status_color': 'orange'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_complete_mobile(request, intervention_id):
    """Terminer une intervention depuis l'interface mobile"""
    intervention = get_object_or_404(
        Intervention, 
        id=intervention_id, 
        technicien=request.user
    )
    
    if intervention.statut != 'en_cours':
        return JsonResponse({
            'success': False, 
            'error': 'Cette intervention ne peut pas être terminée'
        })
    
    try:
        commentaire = request.POST.get('commentaire_technicien', '').strip()
        cout_reel = request.POST.get('cout_reel')
        
        # Validation
        if not commentaire:
            return JsonResponse({
                'success': False,
                'error': 'Un rapport est obligatoire pour terminer l\'intervention'
            })
        
        # Coût réel optionnel
        cout_value = None
        if cout_reel:
            try:
                cout_value = float(cout_reel)
            except ValueError:
                pass
        
        intervention.complete_intervention(
            commentaire=commentaire,
            cout_reel=cout_value
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Intervention terminée avec succès !',
            'new_status': 'complete',
            'status_text': 'Terminée',
            'status_color': 'green'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def upload_media_mobile(request, item_type, item_id):
    """Upload de médias depuis l'interface mobile (tâche ou intervention)"""
    try:
        # Vérifier le type d'item
        if item_type == 'task':
            item = get_object_or_404(Task, id=item_id, assigne_a=request.user)
            media_model = TaskMedia
            relation_field = 'task'
        elif item_type == 'intervention':
            item = get_object_or_404(Intervention, id=item_id, technicien=request.user)
            media_model = InterventionMedia
            relation_field = 'intervention'
        else:
            return JsonResponse({'success': False, 'error': 'Type d\'item invalide'})
        
        # Récupérer les données
        if 'file' in request.FILES:
            # Upload de fichier classique
            file = request.FILES['file']
            type_media = request.POST.get('type_media', 'photo_apres')
            description = request.POST.get('description', '')
            
        elif 'image_data' in request.POST:
            # Upload depuis caméra (base64)
            image_data = request.POST.get('image_data')
            type_media = request.POST.get('type_media', 'photo_apres')
            description = request.POST.get('description', '')
            
            # Décoder l'image base64
            try:
                format, imgstr = image_data.split(';base64,')
                ext = format.split('/')[-1]
                filename = f"{item_type}_{item_id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
                
                # Créer le fichier
                from django.core.files.base import ContentFile
                file = ContentFile(
                    base64.b64decode(imgstr),
                    name=filename
                )
            except Exception as e:
                return JsonResponse({'success': False, 'error': f'Erreur image: {str(e)}'})
        else:
            return JsonResponse({'success': False, 'error': 'Aucun fichier fourni'})
        
        # Créer le média
        media_data = {
            relation_field: item,
            'type_media': type_media,
            'fichier': file,
            'description': description,
            'uploaded_by': request.user
        }
        
        media = media_model.objects.create(**media_data)
        
        return JsonResponse({
            'success': True,
            'message': 'Fichier uploadé avec succès !',
            'media_id': media.id,
            'file_url': media.fichier.url if media.fichier else None,
            'type_media': media.get_type_media_display()
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def quick_report_mobile(request, item_type, item_id):
    """Formulaire de rapport rapide mobile avec debug amélioré"""
    
    print(f"DEBUG: quick_report_mobile appelé avec item_type={item_type}, item_id={item_id}")
    print(f"DEBUG: Method={request.method}")
    print(f"DEBUG: POST data={request.POST}")
    
    try:
        if item_type == 'task':
            item = get_object_or_404(Task, id=item_id, assigne_a=request.user)
            template = 'employees/mobile/task_quick_report.html'
        elif item_type == 'intervention':
            item = get_object_or_404(Intervention, id=item_id, technicien=request.user)
            template = 'employees/mobile/intervention_quick_report.html'
        else:
            print(f"DEBUG: Type invalide: {item_type}")
            return JsonResponse({'success': False, 'error': f'Type invalide: {item_type}'}, status=400)
        
        print(f"DEBUG: Item trouvé: {item}")
        
        if request.method == 'POST':
            try:
                # Traitement du rapport selon le type
                if item_type == 'task':
                    commentaire = request.POST.get('commentaire', '').strip()
                    print(f"DEBUG: Commentaire task: '{commentaire}'")
                    
                    if commentaire:
                        item.commentaire = commentaire
                        item.save()
                        print(f"DEBUG: Task sauvegardée avec commentaire")
                    else:
                        return JsonResponse({
                            'success': False, 
                            'error': 'Le commentaire ne peut pas être vide'
                        })
                        
                elif item_type == 'intervention':
                    commentaire = request.POST.get('commentaire_technicien', '').strip()
                    cout_reel = request.POST.get('cout_reel', '').strip()
                    
                    print(f"DEBUG: Commentaire intervention: '{commentaire}'")
                    print(f"DEBUG: Coût réel: '{cout_reel}'")
                    
                    if commentaire:
                        item.commentaire_technicien = commentaire
                    else:
                        return JsonResponse({
                            'success': False, 
                            'error': 'Le rapport technique ne peut pas être vide'
                        })
                        
                    if cout_reel:
                        try:
                            item.cout_reel = float(cout_reel)
                            print(f"DEBUG: Coût réel converti: {item.cout_reel}")
                        except ValueError as e:
                            print(f"DEBUG: Erreur conversion coût: {e}")
                            return JsonResponse({
                                'success': False, 
                                'error': 'Le coût doit être un nombre valide'
                            })
                    
                    item.save()
                    print(f"DEBUG: Intervention sauvegardée")
                
                return JsonResponse({
                    'success': True,
                    'message': 'Rapport sauvegardé avec succès !',
                    'redirect': f'/employees/mobile/{item_type}s/{item_id}/'
                })
                
            except Exception as e:
                print(f"DEBUG: Erreur lors de la sauvegarde: {e}")
                return JsonResponse({
                    'success': False, 
                    'error': f'Erreur lors de la sauvegarde: {str(e)}'
                })
        
        # GET request - afficher le formulaire
        context = {
            'item': item,
            'item_type': item_type,
        }
        
        return render(request, template, context)
        
    except Exception as e:
        print(f"DEBUG: Erreur générale: {e}")
        return JsonResponse({
            'success': False, 
            'error': f'Erreur générale: {str(e)}'
        })

@login_required
def my_schedule_mobile(request):
    """Planning personnel de l'employé - Vue mobile"""
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return redirect('dashboard:index')
    
    # Date de référence
    date_param = request.GET.get('date')
    if date_param:
        try:
            from datetime import datetime
            reference_date = datetime.strptime(date_param, '%Y-%m-%d').date()
        except ValueError:
            reference_date = timezone.now().date()
    else:
        reference_date = timezone.now().date()
    
    # Semaine de référence
    start_week = reference_date - timedelta(days=reference_date.weekday())
    
    # Organiser par jour de la semaine
    weekly_schedule = {}
    for i in range(7):
        day = start_week + timedelta(days=i)
        
        # Tâches du jour
        day_tasks = Task.objects.filter(
            assigne_a=request.user,
            date_prevue__date=day
        ).order_by('date_prevue')
        
        # Interventions du jour (basées sur date d'assignation)
        day_interventions = Intervention.objects.filter(
            technicien=request.user,
            date_assignation__date=day
        ).order_by('date_assignation') if request.user.user_type == 'technicien' else []
        
        weekly_schedule[i] = {
            'date': day,
            'day_name': day.strftime('%A'),
            'day_short': day.strftime('%a'),
            'is_today': day == timezone.now().date(),
            'tasks': day_tasks,
            'interventions': day_interventions,
            'total_items': len(day_tasks) + len(day_interventions)
        }
    
    context = {
        'weekly_schedule': weekly_schedule,
        'reference_date': reference_date,
        'week_start': start_week,
        'week_end': start_week + timedelta(days=6),
        'prev_week': start_week - timedelta(days=7),
        'next_week': start_week + timedelta(days=7),
    }
    
    return render(request, 'employees/mobile/schedule.html', context)


@login_required
def offline_data_api(request):
    """API pour données offline PWA"""
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Données essentielles pour fonctionnement offline
    today = timezone.now().date()
    
    # Tâches des 7 prochains jours
    end_date = today + timedelta(days=7)
    tasks = Task.objects.filter(
        assigne_a=request.user,
        date_prevue__date__range=[today, end_date]
    ).select_related('bien')
    
    tasks_data = []
    for task in tasks:
        tasks_data.append({
            'id': task.id,
            'titre': task.titre,
            'description': task.description,
            'type_tache': task.type_tache,
            'priorite': task.priorite,
            'statut': task.statut,
            'date_prevue': task.date_prevue.isoformat(),
            'bien_nom': task.bien.name if task.bien else None,
            'bien_adresse': task.bien.address if task.bien else None,
            'duree_estimee': task.duree_estimee,
        })
    
    # Interventions assignées
    interventions_data = []
    if request.user.user_type == 'technicien':
        interventions = Intervention.objects.filter(
            technicien=request.user,
            statut__in=['assigne', 'en_cours']
        ).select_related('bien', 'locataire__user')
        
        for intervention in interventions:
            interventions_data.append({
                'id': intervention.id,
                'numero_intervention': intervention.numero_intervention,
                'titre': intervention.titre,
                'description': intervention.description,
                'type_intervention': intervention.type_intervention,
                'priorite': intervention.priorite,
                'statut': intervention.statut,
                'date_signalement': intervention.date_signalement.isoformat(),
                'bien_nom': intervention.bien.name,
                'bien_adresse': intervention.bien.address,
                'cout_estime': float(intervention.cout_estime) if intervention.cout_estime else None,
                'locataire_nom': intervention.locataire.user.get_full_name() if intervention.locataire else None,
            })
    
    return JsonResponse({
        'success': True,
        'timestamp': timezone.now().isoformat(),
        'user': {
            'id': request.user.id,
            'name': request.user.get_full_name(),
            'type': request.user.user_type,
        },
        'tasks': tasks_data,
        'interventions': interventions_data,
        'constants': {
            'task_types': dict(Task._meta.get_field('type_tache').choices),
            'priorities': dict(Task._meta.get_field('priorite').choices),
            'statuses': dict(Task._meta.get_field('statut').choices),
            'intervention_types': dict(Intervention._meta.get_field('type_intervention').choices),
        }
    })


# === VUES DE STATISTIQUES EMPLOYÉ ===

@login_required
def my_stats_api(request):
    """API des statistiques personnelles de l'employé"""
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Période (7 derniers jours par défaut)
    period_days = int(request.GET.get('days', 7))
    start_date = timezone.now().date() - timedelta(days=period_days)
    
    # Statistiques des tâches
    my_tasks = Task.objects.filter(assigne_a=request.user)
    period_tasks = my_tasks.filter(date_prevue__date__gte=start_date)
    
    task_stats = {
        'total_tasks': my_tasks.count(),
        'completed_tasks': my_tasks.filter(statut='complete').count(),
        'period_tasks': period_tasks.count(),
        'period_completed': period_tasks.filter(statut='complete').count(),
        'overdue_tasks': my_tasks.filter(
            statut__in=['planifie', 'en_cours'],
            date_prevue__lt=timezone.now()
        ).count(),
    }
    
    # Statistiques des interventions (si technicien)
    intervention_stats = {}
    if request.user.user_type == 'technicien':
        my_interventions = Intervention.objects.filter(technicien=request.user)
        period_interventions = my_interventions.filter(date_signalement__date__gte=start_date)
        
        # Satisfaction moyenne
        avg_satisfaction = my_interventions.filter(
            satisfaction_locataire__isnull=False
        ).aggregate(avg=models.Avg('satisfaction_locataire'))['avg']
        
        intervention_stats = {
            'total_interventions': my_interventions.count(),
            'completed_interventions': my_interventions.filter(statut='complete').count(),
            'period_interventions': period_interventions.count(),
            'period_completed': period_interventions.filter(statut='complete').count(),
            'avg_satisfaction': round(avg_satisfaction, 2) if avg_satisfaction else None,
        }
    
    return JsonResponse({
        'success': True,
        'period_days': period_days,
        'task_stats': task_stats,
        'intervention_stats': intervention_stats,
    })


# === PWA MANIFEST ET SERVICE WORKER ===

@login_required
def pwa_manifest(request):
    """Génération du manifest PWA"""
    from django.http import JsonResponse
    
    manifest = {
        "name": "Seyni Properties - Employés",
        "short_name": "Seyni Employés",
        "description": "Application mobile pour les employés Seyni Properties",
        "start_url": "/employees/mobile/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#3B82F6",
        "orientation": "portrait",
        "scope": "/employees/",
        "icons": [
            {
                "src": "/static/img/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable"
            },
            {
                "src": "/static/img/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any"
            }
        ],
        "shortcuts": [
            {
                "name": "Mes tâches",
                "short_name": "Tâches",
                "description": "Voir mes tâches du jour",
                "url": "/employees/mobile/tasks/",
                "icons": [{"src": "/static/img/tasks-icon.png", "sizes": "96x96"}]
            },
            {
                "name": "Interventions",
                "short_name": "Interventions",
                "description": "Mes interventions assignées",
                "url": "/employees/mobile/interventions/",
                "icons": [{"src": "/static/img/interventions-icon.png", "sizes": "96x96"}]
            }
        ]
    }
    
    response = JsonResponse(manifest)
    response['Content-Type'] = 'application/manifest+json'
    return response


from django.http import HttpResponse
from django.template.loader import render_to_string

def service_worker(request):
    """Service Worker pour PWA"""
    sw_content = render_to_string('employees/mobile/sw.js', {
        'version': '1.0.0',
        'cache_name': 'seyni-employees-v1'
    })
    
    response = HttpResponse(sw_content, content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    return response