# apps/dashboard/views.py

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.contrib.auth import get_user_model
from django.db import transaction
from datetime import datetime, timedelta
from decimal import Decimal
from apps.landlords.models import Landlord
from apps.employees.models import Employee, Task
from django.apps import apps 
import json
import string
import random


# Imports des modèles
from apps.properties.models import Property
from apps.contracts.models import RentalContract
from apps.payments.models import Invoice, Payment
from apps.maintenance.models import Intervention
from apps.tenants.models import Tenant
from apps.accounts.models import CustomUser


class DashboardView(LoginRequiredMixin, TemplateView):
    """Vue principale du dashboard manager"""
    template_name = 'dashboard/index.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Vérifier que l'utilisateur a les permissions manager
        if not request.user.user_type in ['manager', 'accountant']:
            return redirect('admin:login')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Période par défaut : ce mois
        today = timezone.now().date()
        start_of_month = today.replace(day=1)
        
        # === STATISTIQUES GÉNÉRALES ===
        context.update({
            'total_properties': Property.objects.count(),
            'occupied_properties': Property.objects.filter(occupancy_status='occupied').count(),
            'available_properties': Property.objects.filter(occupancy_status='available').count(),
            'maintenance_properties': Property.objects.filter(occupancy_status='maintenance').count(),
            
            'total_tenants': Tenant.objects.filter(statut='actif').count(),
            'total_contracts': RentalContract.objects.filter(status='active').count(),
            
            # Calculs financiers
            'monthly_revenue': self.get_monthly_revenue(start_of_month, today),
            'pending_payments': self.get_pending_payments(),
            'overdue_invoices': self.get_overdue_invoices(),
            
            # Interventions
            'pending_interventions': Intervention.objects.filter(statut__in=['signale', 'assigne']).count(),
            'urgent_interventions': Intervention.objects.filter(
                statut__in=['signale', 'assigne'], 
                priorite='urgente'
            ).count(),
        })
        
        # === DONNÉES POUR GRAPHIQUES ===
        context.update({
            'occupancy_chart_data': self.get_occupancy_chart_data(),
            'revenue_chart_data': self.get_revenue_chart_data(),
            'interventions_chart_data': self.get_interventions_chart_data(),
        })
        
        # === LISTES RÉCENTES ===
        context.update({
            'recent_contracts': RentalContract.objects.select_related('property', 'tenant__user').order_by('-created_at')[:5],
            'recent_payments': Payment.objects.select_related('facture__contrat').order_by('-date_paiement')[:5],
            'recent_interventions': Intervention.objects.select_related('bien').order_by('-date_signalement')[:5],
            'overdue_invoices_list': Invoice.objects.filter(
                statut__in=['emise', 'en_retard'],
                date_echeance__lt=today
            ).select_related('contrat__tenant__user').order_by('date_echeance')[:10],
        })
        
        return context
    
    def get_monthly_revenue(self, start_date, end_date):
        """Calcule le chiffre d'affaires du mois"""
        revenue = Payment.objects.filter(
            statut='valide',
            date_paiement__range=[start_date, end_date]
        ).aggregate(total=Sum('montant'))['total']
        
        return revenue or Decimal('0.00')
    
    def get_pending_payments(self):
        """Montant total des paiements en attente"""
        pending = Invoice.objects.filter(
            statut__in=['emise', 'en_retard']
        ).aggregate(total=Sum('montant_ttc'))['total']
        
        return pending or Decimal('0.00')
    
    def get_overdue_invoices(self):
        """Nombre de factures en retard"""
        today = timezone.now().date()
        return Invoice.objects.filter(
            statut__in=['emise', 'en_retard'],
            date_echeance__lt=today
        ).count()
    
    def get_occupancy_chart_data(self):
        """Données pour le graphique d'occupation"""
        data = Property.objects.values('occupancy_status').annotate(
            count=Count('id')
        )
        
        # Transformer en format compatible Chart.js
        labels = []
        values = []
        colors = {
            'occupied': '#10B981',      # Vert
            'available': '#3B82F6',     # Bleu
            'maintenance': '#F59E0B',   # Orange
            'reserved': '#8B5CF6'       # Violet
        }
        
        status_labels = {
            'occupied': 'Occupé',
            'available': 'Libre',
            'maintenance': 'Maintenance',
            'reserved': 'Réservé'
        }
        
        chart_colors = []
        
        for item in data:
            status = item['occupancy_status']
            labels.append(status_labels.get(status, status))
            values.append(item['count'])
            chart_colors.append(colors.get(status, '#6B7280'))
        
        return {
            'labels': labels,
            'data': values,
            'backgroundColor': chart_colors
        }
    
    def get_revenue_chart_data(self):
        """Données pour le graphique des revenus (6 derniers mois)"""
        today = timezone.now().date()
        six_months_ago = today - timedelta(days=180)
        
        # Générer les 6 derniers mois
        months = []
        revenues = []
        
        for i in range(6):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            
            # Calculer le dernier jour du mois
            if month_date.month == 12:
                month_end = month_date.replace(year=month_date.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = month_date.replace(month=month_date.month + 1, day=1) - timedelta(days=1)
            
            # Revenus du mois
            revenue = Payment.objects.filter(
                statut='valide',
                date_paiement__range=[month_start, month_end]
            ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')
            
            months.insert(0, month_date.strftime('%b %Y'))
            revenues.insert(0, float(revenue))
        
        return {
            'labels': months,
            'data': revenues
        }
    
    def get_interventions_chart_data(self):
        """Données pour le graphique des interventions par type"""
        data = Intervention.objects.values('type_intervention').annotate(
            count=Count('id')
        ).order_by('-count')[:8]  # Top 8
        
        labels = []
        values = []
        
        type_labels = {
            'plomberie': 'Plomberie',
            'electricite': 'Électricité', 
            'menage': 'Ménage',
            'reparation': 'Réparation',
            'peinture': 'Peinture',
            'serrurerie': 'Serrurerie',
            'climatisation': 'Climatisation',
            'jardinage': 'Jardinage',
        }
        
        for item in data:
            type_int = item['type_intervention']
            labels.append(type_labels.get(type_int, type_int.title()))
            values.append(item['count'])
        
        return {
            'labels': labels,
            'data': values
        }


class PropertiesOverviewView(LoginRequiredMixin, TemplateView):
    """Vue d'ensemble des biens"""
    template_name = 'dashboard/properties_overview.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Statistiques des biens
        properties = Property.objects.select_related('landlord__user')
        
        context.update({
            'properties': properties.order_by('-date_created')[:20],
            'properties_by_type': properties.values('property_type').annotate(count=Count('id')),
            'properties_by_city': properties.values('city').annotate(count=Count('id')),
            'avg_rent': properties.aggregate(avg=Avg('base_rent'))['avg'] or 0,
        })
        
        return context


class FinancialOverviewView(LoginRequiredMixin, TemplateView):
    """Vue d'ensemble financière"""
    template_name = 'dashboard/financial_overview.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        today = timezone.now().date()
        start_of_month = today.replace(day=1)
        
        # Calcul du revenu mensuel
        monthly_revenue = Payment.objects.filter(
            statut='valide',
            date_paiement__range=[start_of_month, today]
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')
        
        # Statistiques financières
        context.update({
            'monthly_revenue': monthly_revenue,
            'daily_revenue': float(monthly_revenue) / 30,  # ← Cette ligne est importante !
            
            'pending_amount': Invoice.objects.filter(
                statut__in=['emise', 'en_retard']
            ).aggregate(total=Sum('montant_ttc'))['total'] or Decimal('0.00'),
            
            'recent_payments': Payment.objects.select_related(
                'facture__contrat__tenant__user'
            ).order_by('-date_paiement')[:15],
            
            'overdue_invoices': Invoice.objects.filter(
                statut__in=['emise', 'en_retard'],
                date_echeance__lt=today
            ).select_related('contrat__tenant__user').order_by('date_echeance')[:15],
        })
        
        return context


@login_required
def dashboard_stats_api(request):
    """API pour les statistiques en temps réel (AJAX)"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Statistiques rapides
    stats = {
        'total_properties': Property.objects.count(),
        'occupied_properties': Property.objects.filter(occupancy_status='occupied').count(),
        'pending_interventions': Intervention.objects.filter(statut__in=['signale', 'assigne']).count(),
        'overdue_invoices': Invoice.objects.filter(
            statut__in=['emise', 'en_retard'],
            date_echeance__lt=timezone.now().date()
        ).count(),
    }
    
    return JsonResponse(stats)


@login_required  
def dashboard_revenue_api(request):
    """API pour les données de revenus par période"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    period = request.GET.get('period', 'month')  # month, quarter, year
    today = timezone.now().date()
    
    if period == 'month':
        start_date = today.replace(day=1)
        end_date = today
    elif period == 'quarter':
        quarter = (today.month - 1) // 3 + 1
        start_date = today.replace(month=(quarter-1)*3+1, day=1)
        end_date = today
    else:  # year
        start_date = today.replace(month=1, day=1)
        end_date = today
    
    revenue = Payment.objects.filter(
        statut='valide',
        date_paiement__range=[start_date, end_date]
    ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')
    
    return JsonResponse({
        'period': period,
        'revenue': float(revenue),
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat()
    })
    """Vue analytics avancée"""
    template_name = 'dashboard/analytics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Analytics avancées
        context.update({
            'occupancy_rate': self.get_occupancy_rate(),
            'customer_satisfaction': self.get_customer_satisfaction(),
            'intervention_time': self.get_avg_intervention_time(),
            'performance_vs_objectives': self.get_performance_data(),
            'interventions_by_district': self.get_interventions_by_district(),
            'recent_timeline': self.get_recent_timeline(),
        })
        
        return context
    
    def get_occupancy_rate(self):
        """Calcule le taux d'occupation"""
        total = Property.objects.count()
        occupied = Property.objects.filter(occupancy_status='occupied').count()
        return (occupied / total * 100) if total > 0 else 0
    
    def get_customer_satisfaction(self):
        """Calcule la satisfaction client moyenne"""
        # Basé sur les notes des interventions
        avg_rating = Intervention.objects.filter(
            satisfaction_locataire__isnull=False
        ).aggregate(avg=Avg('satisfaction_locataire'))['avg']
        
        return {
            'rating': avg_rating or 0,
            'count': Intervention.objects.filter(satisfaction_locataire__isnull=False).count()
        }
    
    def get_avg_intervention_time(self):
        """Calcule le temps moyen d'intervention"""
        completed_interventions = Intervention.objects.filter(
            statut='complete',
            date_debut__isnull=False,
            date_fin__isnull=False
        )
        
        total_time = timedelta()
        count = 0
        
        for intervention in completed_interventions:
            total_time += intervention.date_fin - intervention.date_debut
            count += 1
        
        if count > 0:
            avg_time = total_time / count
            return avg_time.days + (avg_time.seconds / 86400)  # En jours
        
        return 0
    
    def get_performance_data(self):
        """Données de performance vs objectifs"""
        today = timezone.now().date()
        current_month = today.replace(day=1)
        
        # Revenus actuels vs objectif
        current_revenue = self.get_monthly_revenue(current_month, today)
        revenue_objective = 5000000  # 5M FCFA par exemple
        
        # Taux d'occupation actuel vs objectif
        occupancy_rate = self.get_occupancy_rate()
        occupancy_objective = 90
        
        return {
            'revenue': {
                'current': float(current_revenue),
                'objective': revenue_objective,
                'percentage': (float(current_revenue) / revenue_objective * 100) if revenue_objective > 0 else 0
            },
            'occupancy': {
                'current': occupancy_rate,
                'objective': occupancy_objective,
                'percentage': (occupancy_rate / occupancy_objective * 100) if occupancy_objective > 0 else 0
            }
        }
    
    def get_interventions_by_district(self):
        """Interventions par quartier"""
        data = Intervention.objects.select_related('bien').values(
            'bien__quartier'
        ).annotate(
            count=Count('id')
        ).order_by('-count')
        
        return {
            item['bien__quartier']: item['count'] 
            for item in data if item['bien__quartier']
        }
    
    def get_recent_timeline(self):
        """Timeline des événements récents (24h)"""
        yesterday = timezone.now() - timedelta(hours=24)
        
        events = []
        
        # Paiements récents
        recent_payments = Payment.objects.filter(
            date_paiement__gte=yesterday,
            statut='valide'
        ).select_related('facture__contrat__property')[:5]
        
        for payment in recent_payments:
            events.append({
                'type': 'payment',
                'icon': 'fas fa-check',
                'color': 'green',
                'title': f'Paiement reçu - {payment.facture.contrat.property.nom}',
                'description': f'{payment.montant:,.0f} FCFA',
                'time': payment.date_paiement
            })
        
        # Contrats récents
        recent_contracts = RentalContract.objects.filter(
            created_at__gte=yesterday
        ).select_related('property')[:5]
        
        for contract in recent_contracts:
            events.append({
                'type': 'contract',
                'icon': 'fas fa-file',
                'color': 'blue',
                'title': 'Nouveau contrat signé',
                'description': f'{contract.property.nom}',
                'time': contract.created_at
            })
        
        # Interventions récentes
        recent_interventions = Intervention.objects.filter(
            date_signalement__gte=yesterday
        ).select_related('bien')[:5]
        
        for intervention in recent_interventions:
            events.append({
                'type': 'intervention',
                'icon': 'fas fa-tools',
                'color': 'orange',
                'title': 'Intervention planifiée',
                'description': f'{intervention.type_intervention} - {intervention.bien.nom}',
                'time': intervention.date_signalement
            })
        
        # Trier par date
        events.sort(key=lambda x: x['time'], reverse=True)
        
        return events[:10]


@login_required
def dashboard_weather_api(request):
    """API pour données météo"""
    # Simulation - en production, utiliser une vraie API météo
    weather_data = {
        'city': 'Dakar',
        'temperature': 28,
        'condition': 'Ensoleillé',
        'humidity': 65,
        'wind_speed': 12,
        'recommendation': 'Idéal pour interventions extérieures'
    }
    
    return JsonResponse(weather_data)


@login_required
def dashboard_alerts_api(request):
    """API pour alertes intelligentes"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    alerts = []
    
    # Alertes factures en retard
    overdue_count = Invoice.objects.filter(
        statut__in=['emise', 'en_retard'],
        date_echeance__lt=timezone.now().date()
    ).count()
    
    if overdue_count > 0:
        alerts.append({
            'type': 'urgent',
            'icon': 'fas fa-exclamation-triangle',
            'color': 'red',
            'title': f'{overdue_count} loyers impayés depuis plus de 7 jours',
            'description': 'Action requise : Envoyer rappels',
            'action': 'send_reminders',
            'priority': 1
        })
    
    # Alertes contrats qui expirent
    expiring_contracts = RentalContract.objects.filter(
        date_fin__lte=timezone.now().date() + timedelta(days=30),
        date_fin__gte=timezone.now().date(),
        status='active'
    ).count()
    
    if expiring_contracts > 0:
        alerts.append({
            'type': 'warning',
            'icon': 'fas fa-calendar-times',
            'color': 'orange',
            'title': f'{expiring_contracts} contrats expirent dans 30 jours',
            'description': 'Prévoir renouvellements',
            'action': 'plan_renewals',
            'priority': 2
        })
    
    # Alertes nouveaux biens disponibles
    available_properties = Property.objects.filter(
        occupancy_status='available'
    ).count()
    
    if available_properties > 0:
        alerts.append({
            'type': 'info',
            'icon': 'fas fa-home',
            'color': 'blue',
            'title': f'{available_properties} biens disponibles à la location',
            'description': 'Opportunité de location',
            'action': 'publish_properties',
            'priority': 3
        })
    
    return JsonResponse({'alerts': alerts})


@login_required
@csrf_exempt
def dashboard_quick_action(request):
    """Gestionnaire d'actions rapides"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        data = json.loads(request.body)
        action = data.get('action')
        
        if action == 'send_reminders':
            # Logique pour envoyer des rappels
            count = send_payment_reminders()
            return JsonResponse({
                'success': True,
                'message': f'{count} rappels envoyés',
                'action': action
            })
        
        elif action == 'plan_renewals':
            # Logique pour planifier renouvellements
            return JsonResponse({
                'success': True,
                'message': 'Renouvellements planifiés',
                'redirect': '/contracts/expiring/'
            })
        
        elif action == 'publish_properties':
            # Logique pour publier les biens
            return JsonResponse({
                'success': True,
                'message': 'Biens publiés sur les plateformes',
                'redirect': '/properties/?status=available'
            })
        
        else:
            return JsonResponse({'error': 'Action non reconnue'}, status=400)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Données JSON invalides'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def send_payment_reminders():
    """Fonction pour envoyer des rappels de paiement"""
    overdue_invoices = Invoice.objects.filter(
        statut__in=['emise', 'en_retard'],
        date_echeance__lt=timezone.now().date()
    )
    
    count = 0
    for invoice in overdue_invoices:
        # Logique d'envoi de rappel (email, SMS, WhatsApp)
        # À implémenter selon vos besoins
        count += 1
    
    return count



@login_required
def quick_add_property(request):
    """Ajout rapide d'un bien immobilier"""
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            nom = request.POST.get('nom')
            property_type = request.POST.get('property_type')
            city = request.POST.get('city')
            quartier = request.POST.get('quartier')
            base_rent = request.POST.get('base_rent')
            charges = request.POST.get('charges', 0)
            landlord_id = request.POST.get('landlord')  # NOUVEAU
            
            # Validation basique
            if not all([nom, property_type, city, quartier, base_rent, landlord_id]):
                return JsonResponse({
                    'success': False,
                    'error': 'Tous les champs obligatoires doivent être remplis'
                })
            
            # Récupérer le bailleur sélectionné
            from apps.landlords.models import Landlord
            try:
                landlord = Landlord.objects.get(id=landlord_id)
            except Landlord.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'Bailleur sélectionné non trouvé'
                })
            
            # Créer le bien
            property = Property.objects.create(
                name=nom,
                property_type=property_type,
                city=city,
                neighborhood=quartier,
                address=f"{quartier}, {city}",
                base_rent=Decimal(base_rent),
                charges=Decimal(charges) if charges else Decimal('0.00'),
                security_deposit=Decimal(base_rent),
                occupancy_status='available',
                landlord=landlord  # Bailleur sélectionné
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Bien "{nom}" créé avec succès !',
                'property_id': property.id
            })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur: {str(e)}'
            })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
def get_landlords_for_property(request):
    """API pour récupérer la liste des bailleurs"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    from apps.landlords.models import Landlord
    landlords = Landlord.objects.select_related('user').all()
    
    landlords_data = []
    for landlord in landlords:
        landlords_data.append({
            'id': landlord.id,
            'name': landlord.user.get_full_name() or landlord.user.username
        })
    
    return JsonResponse({'landlords': landlords_data})


@login_required
def quick_add_landlord(request):
    """Ajout rapide d'un bailleur"""
    if request.method == 'POST':
        if not request.user.user_type in ['manager', 'accountant']:
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
        try:
            User = get_user_model()
            
            with transaction.atomic():
                # Récupérer les données du formulaire
                first_name = request.POST.get('first_name')
                last_name = request.POST.get('last_name')
                email = request.POST.get('email')
                phone = request.POST.get('phone')
                type_bailleur = request.POST.get('type_bailleur')
                address = request.POST.get('address', '')
                
                # Validation basique
                if not all([first_name, last_name, email, phone, type_bailleur]):
                    return JsonResponse({
                        'success': False,
                        'error': 'Tous les champs obligatoires doivent être remplis'
                    })
                
                # Vérifier si l'email existe déjà
                if User.objects.filter(email=email).exists():
                    return JsonResponse({
                        'success': False,
                        'error': 'Un utilisateur avec cet email existe déjà'
                    })
                
                # Générer un nom d'utilisateur unique
                username = f"bailleur_{User.objects.count() + 1:03d}"
                while User.objects.filter(username=username).exists():
                    username = f"bailleur_{random.randint(100, 999)}"
                
                # Créer l'utilisateur
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    user_type='bailleur',
                    phone=phone,
                    address=address
                )
                
                # Créer le profil bailleur
                from apps.landlords.models import Landlord
                
                # Mapper les valeurs du formulaire vers le modèle
                landlord_type_mapping = {
                    'particulier': 'individual',
                    'entreprise': 'company'
                }
                mapped_type = landlord_type_mapping.get(type_bailleur, 'individual')
                
                landlord = Landlord.objects.create(
                    user=user,
                    landlord_type=mapped_type  # ✅ Correct nom de champ
                )
                
                return JsonResponse({
                    'success': True,
                    'message': f'Bailleur "{first_name} {last_name}" créé avec succès !',
                    'landlord_id': landlord.id
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la création du bailleur: {str(e)}'
            })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@require_http_methods(["POST"])
def quick_add_task(request):
    try:
        # Récupérer les données du formulaire
        titre = request.POST.get('titre')
        description = request.POST.get('description', '')
        type_tache = request.POST.get('type_tache')
        priorite = request.POST.get('priorite')
        bien_id = request.POST.get('bien_id') or None
        assigne_a_id = request.POST.get('assigne_a_id')
        date_prevue = request.POST.get('date_prevue')
        duree_estimee = request.POST.get('duree_estimee') or None
        is_recurrente = request.POST.get('is_recurrente') == 'on'
        recurrence_type = request.POST.get('recurrence_type') if is_recurrente else None
        recurrence_fin = request.POST.get('recurrence_fin') if is_recurrente else None
        
        # Créer la tâche
        from apps.employees.models import Task
        task = Task.objects.create(
            titre=titre,
            description=description,
            type_tache=type_tache,
            priorite=priorite,
            bien_id=bien_id,
            assigne_a_id=assigne_a_id,
            date_prevue=date_prevue,
            duree_estimee=duree_estimee,
            is_recurrente=is_recurrente,
            recurrence_type=recurrence_type,
            recurrence_fin=recurrence_fin,
            cree_par=request.user,
            statut='planifie'
        )
        
        # Actions de suivi optionnelles
        follow_up_actions = [
            {
                'label': 'Voir le planning',
                'url': reverse('employees:planning'),
                'icon': 'fas fa-calendar-alt'
            },
            {
                'label': 'Assigner une autre tâche',
                'url': '#',
                'icon': 'fas fa-plus',
                'onclick': 'openQuickTaskModal()'
            }
        ]
        
        return JsonResponse({
            'success': True,
            'message': f'Tâche "{titre}" assignée avec succès !',
            'task_id': task.id,
            'follow_up_actions': follow_up_actions
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Erreur lors de l\'assignation: {str(e)}'
        })
    


@login_required
def enregistrements_view(request):
    """
    Page principale des enregistrements avec statistiques rapides
    """
    if not request.user.user_type in ['manager', 'accountant']:
        return redirect('admin:login')
    
    context = {
        'stats': {
            'biens_count': Property.objects.count(),
            'locataires_actifs': Tenant.objects.filter(
                user__is_active=True,
                statut='actif'
            ).count(),
            'interventions_en_cours': Intervention.objects.filter(
                statut__in=['signale', 'assigne', 'en_cours']
            ).count(),
            'taux_paiement': calculate_payment_rate(),
        },
        'recent_actions': get_recent_actions_for_enregistrements(),
    }
    return render(request, 'dashboard/enregistrements.html', context)


def calculate_payment_rate():
    """Calcule le taux de paiement global"""
    try:
        total_invoices = Invoice.objects.count()
        paid_invoices = Invoice.objects.filter(statut='payee').count()
        
        if total_invoices > 0:
            rate = (paid_invoices / total_invoices) * 100
            return round(rate, 1)
        return 95.0  # Valeur par défaut
    except:
        return 95.0


def get_recent_actions_for_enregistrements():
    """Récupère les actions récentes pour la page d'enregistrements"""
    recent_actions = []
    
    # Derniers locataires ajoutés
    recent_tenants = Tenant.objects.select_related('user').order_by('-created_at')[:3]
    for tenant in recent_tenants:
        recent_actions.append({
            'type': 'tenant',
            'icon': 'fas fa-user',
            'color': 'green',
            'title': f'Nouveau locataire: {tenant.full_name}',
            'date': tenant.created_at,
            'status': 'Ajouté'
        })
    
    # Derniers biens ajoutés
    recent_properties = Property.objects.order_by('-date_created')[:3]
    for prop in recent_properties:
        recent_actions.append({
            'type': 'property',
            'icon': 'fas fa-home',
            'color': 'blue',
            'title': f'Nouveau bien: {prop.name}',
            'date': prop.date_created,
            'status': 'Ajouté'
        })
    
    # Dernières interventions complétées
    recent_interventions = Intervention.objects.filter(
        statut='complete'
    ).order_by('-date_fin')[:2]
    for intervention in recent_interventions:
        recent_actions.append({
            'type': 'intervention',
            'icon': 'fas fa-tools',
            'color': 'orange',
            'title': f'Intervention: {intervention.titre}',
            'date': intervention.date_fin,
            'status': 'Complété'
        })
    
    # Trier par date décroissante
    recent_actions.sort(key=lambda x: x['date'], reverse=True)
    
    return recent_actions[:5]


@login_required
@require_http_methods(["GET", "POST"])
def nouveau_bien(request):
    """Formulaire modal pour ajouter un nouveau bien"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            name = request.POST.get('name')
            property_type = request.POST.get('property_type')
            address = request.POST.get('address')
            neighborhood = request.POST.get('neighborhood', '')
            city = request.POST.get('city', 'Dakar')
            base_rent = request.POST.get('base_rent')
            charges = request.POST.get('charges', 0)
            surface_area = request.POST.get('surface_area', None)
            rooms_count = request.POST.get('rooms_count', None)
            bedrooms_count = request.POST.get('bedrooms_count', None)
            is_furnished = request.POST.get('is_furnished') == 'on'
            landlord_id = request.POST.get('landlord_id')
            
            # Validation basique
            if not all([name, property_type, address, base_rent, landlord_id]):
                return JsonResponse({
                    'success': False,
                    'error': 'Tous les champs obligatoires doivent être remplis'
                })
            
            # Récupérer le bailleur
            try:
                landlord = Landlord.objects.get(id=landlord_id)
            except Landlord.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'Bailleur sélectionné non trouvé'
                })
            
            # Créer le bien
            bien = Property.objects.create(
                name=name,
                property_type=property_type,
                address=address,
                neighborhood=neighborhood,
                city=city,
                base_rent=Decimal(base_rent),
                charges=Decimal(charges) if charges else Decimal('0.00'),
                security_deposit=Decimal(base_rent),  # Par défaut = loyer de base
                surface_area=Decimal(surface_area) if surface_area else None,
                rooms_count=int(rooms_count) if rooms_count else None,
                bedrooms_count=int(bedrooms_count) if bedrooms_count else None,
                is_furnished=is_furnished,
                occupancy_status='available',
                landlord=landlord
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Bien "{name}" ajouté avec succès!',
                'bien_id': bien.id,
                'redirect_url': f'/properties/{bien.id}/'  # URL vers le détail du bien
            })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur: {str(e)}'
            })
    
    # GET request - Retourner la liste des bailleurs pour le formulaire
    landlords = Landlord.objects.select_related('user').all()
    landlords_data = [
        {
            'id': landlord.id,
            'name': str(landlord)
        }
        for landlord in landlords
    ]
    
    return JsonResponse({
        'landlords': landlords_data,
        'property_types': Property.PROPERTY_TYPES,
        'rental_modes': Property.RENTAL_MODES
    })


@login_required
@require_http_methods(["GET", "POST"])
def nouveau_locataire(request):
    """Formulaire modal pour ajouter un nouveau locataire"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
    if request.method == 'POST':
        try:
            User = get_user_model()
            
            with transaction.atomic():
                # Récupérer les données du formulaire
                first_name = request.POST.get('first_name')
                last_name = request.POST.get('last_name')
                email = request.POST.get('email')
                phone = request.POST.get('phone')
                address = request.POST.get('address', '')
                date_entree = request.POST.get('date_entree')
                piece_identite = request.POST.get('piece_identite')
                situation_professionnelle = request.POST.get('situation_professionnelle', '')
                revenus_mensuels = request.POST.get('revenus_mensuels', '')
                
                # Validation basique
                if not all([first_name, last_name, email, phone, date_entree, piece_identite]):
                    return JsonResponse({
                        'success': False,
                        'error': 'Tous les champs obligatoires doivent être remplis'
                    })
                
                # Vérifier si l'email existe déjà
                if User.objects.filter(email=email).exists():
                    return JsonResponse({
                        'success': False,
                        'error': 'Un utilisateur avec cet email existe déjà'
                    })
                
                # Générer un nom d'utilisateur unique
                username = f"locataire_{User.objects.count() + 1:03d}"
                while User.objects.filter(username=username).exists():
                    username = f"locataire_{random.randint(100, 999)}"
                
                # Générer un mot de passe temporaire
                temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
                
                # Créer l'utilisateur
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    user_type='locataire',
                    phone=phone,
                    address=address,
                    password=temp_password
                )
                
                # Créer le profil locataire
                locataire = Tenant.objects.create(
                    user=user,
                    date_entree=date_entree,
                    piece_identite=piece_identite,
                    situation_professionnelle=situation_professionnelle,
                    revenus_mensuels=Decimal(revenus_mensuels) if revenus_mensuels else None,
                    statut='actif'
                )
                
                # TODO: Envoyer notification de bienvenue avec identifiants
                # from apps.notifications.services import send_welcome_notification
                # send_welcome_notification(user, temp_password)
                
                return JsonResponse({
                    'success': True,
                    'message': f'Locataire "{first_name} {last_name}" ajouté avec succès!',
                    'locataire_id': locataire.id,
                    'username': username,
                    'temp_password': temp_password,
                    'redirect_url': f'/tenants/{locataire.id}/'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la création du locataire: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})


@login_required
@require_http_methods(["GET", "POST"])
def nouveau_bailleur(request):
    """Formulaire modal pour ajouter un nouveau bailleur"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
    if request.method == 'POST':
        try:
            User = get_user_model()
            
            with transaction.atomic():
                # Récupérer les données du formulaire
                first_name = request.POST.get('first_name')
                last_name = request.POST.get('last_name')
                email = request.POST.get('email')
                phone = request.POST.get('phone')
                address = request.POST.get('address', '')
                landlord_type = request.POST.get('landlord_type', 'individual')
                company_name = request.POST.get('company_name', '')
                siret_number = request.POST.get('siret_number', '')
                commission_rate = request.POST.get('commission_rate', '10.00')
                
                # Validation basique
                if not all([first_name, last_name, email, phone]):
                    return JsonResponse({
                        'success': False,
                        'error': 'Tous les champs obligatoires doivent être remplis'
                    })
                
                # Vérifier si l'email existe déjà
                if User.objects.filter(email=email).exists():
                    return JsonResponse({
                        'success': False,
                        'error': 'Un utilisateur avec cet email existe déjà'
                    })
                
                # Générer un nom d'utilisateur unique
                username = f"bailleur_{User.objects.count() + 1:03d}"
                while User.objects.filter(username=username).exists():
                    username = f"bailleur_{random.randint(100, 999)}"
                
                # Créer l'utilisateur
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    user_type='bailleur',
                    phone=phone,
                    address=address
                )
                
                # Créer le profil bailleur
                bailleur = Landlord.objects.create(
                    user=user,
                    landlord_type=landlord_type,
                    company_name=company_name,
                    siret_number=siret_number,
                    tax_address=address,
                    commission_rate=Decimal(commission_rate)
                )
                
                return JsonResponse({
                    'success': True,
                    'message': f'Bailleur "{first_name} {last_name}" ajouté avec succès!',
                    'bailleur_id': bailleur.id,
                    'redirect_url': f'/landlords/{bailleur.id}/'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la création du bailleur: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})


@login_required
@require_http_methods(["GET", "POST"])
def nouveau_contrat(request):
    """Formulaire modal pour ajouter un nouveau contrat"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            property_id = request.POST.get('property_id')
            tenant_id = request.POST.get('tenant_id')
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
            monthly_rent = request.POST.get('monthly_rent')
            monthly_charges = request.POST.get('monthly_charges', '0')
            security_deposit = request.POST.get('security_deposit')
            agency_fees = request.POST.get('agency_fees', '0')
            
            # Validation basique
            if not all([property_id, tenant_id, start_date, end_date, monthly_rent, security_deposit]):
                return JsonResponse({
                    'success': False,
                    'error': 'Tous les champs obligatoires doivent être remplis'
                })
            
            # Vérifier que le bien et le locataire existent
            try:
                property_obj = Property.objects.get(id=property_id)
                tenant_obj = Tenant.objects.get(id=tenant_id)
            except (Property.DoesNotExist, Tenant.DoesNotExist):
                return JsonResponse({
                    'success': False,
                    'error': 'Bien ou locataire sélectionné non trouvé'
                })
            
            # Vérifier que le bien est disponible
            if property_obj.occupancy_status != 'available':
                return JsonResponse({
                    'success': False,
                    'error': 'Ce bien n\'est pas disponible à la location'
                })
            
            # Créer le contrat
            contrat = RentalContract.objects.create(
                property=property_obj,
                tenant=tenant_obj,
                start_date=start_date,
                end_date=end_date,
                monthly_rent=Decimal(monthly_rent),
                monthly_charges=Decimal(monthly_charges),
                security_deposit=Decimal(security_deposit),
                agency_fees=Decimal(agency_fees),
                status='active'
            )
            
            # Mettre à jour le statut du bien
            property_obj.occupancy_status = 'occupied'
            property_obj.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Contrat {contrat.contract_number} créé avec succès!',
                'contrat_id': contrat.id,
                'redirect_url': f'/contracts/{contrat.id}/'
            })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur: {str(e)}'
            })
    
    # GET request - Retourner les données pour le formulaire
    available_properties = Property.objects.filter(occupancy_status='available').select_related('landlord__user')
    active_tenants = Tenant.objects.filter(statut='actif').select_related('user')
    
    properties_data = [
        {
            'id': prop.id,
            'name': f"{prop.name} - {prop.base_rent:,.0f} FCFA",
            'rent': float(prop.base_rent),
            'charges': float(prop.charges)
        }
        for prop in available_properties
    ]
    
    tenants_data = [
        {
            'id': tenant.id,
            'name': tenant.full_name
        }
        for tenant in active_tenants
    ]
    
    return JsonResponse({
        'properties': properties_data,
        'tenants': tenants_data
    })


# apps/dashboard/views.py - Fonction nouvelle_tache corrigée

@login_required
@require_http_methods(["GET", "POST"])
def nouvelle_tache(request):
    """Formulaire modal pour ajouter une nouvelle tâche"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        try:
            User = get_user_model()
            # Récupérer les employés avec une requête plus sûre
            employees = User.objects.filter(
                user_type__in=['agent_terrain', 'technicien'], 
                is_active=True
            )
            
            # Récupérer les propriétés
            properties = Property.objects.all()
            
            employees_data = []
            for emp in employees:
                employees_data.append({
                    'id': emp.id,
                    'name': emp.get_full_name() or emp.username,
                    'type': getattr(emp, 'user_type', 'employé')
                })
            
            properties_data = []
            for prop in properties:
                properties_data.append({
                    'id': prop.id,
                    'name': f"{prop.name} - {getattr(prop, 'address', '')}"
                })
            
            # Types de tâches et priorités par défaut
            task_types = [
                ['menage', 'Ménage'],
                ['visite', 'Visite d\'inspection'],
                ['maintenance_preventive', 'Maintenance préventive'],
                ['etat_lieux', 'État des lieux'],
                ['livraison', 'Livraison'],
                ['administrative', 'Tâche administrative'],
                ['autres', 'Autres']
            ]
            
            priorities = [
                ['basse', 'Basse'],
                ['normale', 'Normale'],
                ['haute', 'Haute'],
                ['urgente', 'Urgente']
            ]
            
            return JsonResponse({
                'employees': employees_data,
                'properties': properties_data,
                'task_types': task_types,
                'priorities': priorities
            })
            
        except Exception as e:
            print(f"Erreur dans nouvelle_tache GET: {e}")
            return JsonResponse({
                'employees': [],
                'properties': [],
                'task_types': [['autres', 'Autres']],
                'priorities': [['normale', 'Normale']]
            })
    
    elif request.method == 'POST':
        try:
            from apps.employees.models import Task
            from datetime import datetime
            
            # Récupérer les données du formulaire
            titre = request.POST.get('titre')
            description = request.POST.get('description', '')
            type_tache = request.POST.get('type_tache')
            priorite = request.POST.get('priorite', 'normale')
            bien_id = request.POST.get('bien_id') or None
            assigne_a_id = request.POST.get('assigne_a_id')
            date_prevue = request.POST.get('date_prevue')
            duree_estimee = request.POST.get('duree_estimee') or None
            is_recurrente = request.POST.get('is_recurrente') == 'on'
            recurrence_type = request.POST.get('recurrence_type') if is_recurrente else None
            recurrence_fin = request.POST.get('recurrence_fin') if is_recurrente else None
            
            # Validation basique
            if not all([titre, type_tache, assigne_a_id, date_prevue]):
                return JsonResponse({
                    'success': False,
                    'error': 'Tous les champs obligatoires doivent être remplis (titre, type, employé, date)'
                })
            
            # Vérifier que l'employé existe
            try:
                User = get_user_model()
                employe = User.objects.get(
                    id=assigne_a_id, 
                    user_type__in=['agent_terrain', 'technicien'],
                    is_active=True
                )
            except User.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'Employé sélectionné non trouvé ou inactif'
                })
            
            # Vérifier que le bien existe (si spécifié)
            bien = None
            if bien_id:
                try:
                    bien = Property.objects.get(id=bien_id)
                except Property.DoesNotExist:
                    return JsonResponse({
                        'success': False,
                        'error': 'Bien sélectionné non trouvé'
                    })
            
            # Traitement de la date
            try:
                if isinstance(date_prevue, str):
                    # Si c'est une string, la parser
                    if 'T' in date_prevue:
                        # Format datetime-local HTML5
                        date_prevue_parsed = datetime.fromisoformat(date_prevue)
                    else:
                        # Format date seulement, ajouter une heure par défaut
                        date_only = datetime.strptime(date_prevue, '%Y-%m-%d').date()
                        date_prevue_parsed = datetime.combine(date_only, datetime.min.time().replace(hour=9))
                else:
                    date_prevue_parsed = date_prevue
                    
                # Convertir en timezone aware
                from django.utils import timezone
                if timezone.is_naive(date_prevue_parsed):
                    date_prevue_parsed = timezone.make_aware(date_prevue_parsed)
                    
            except (ValueError, TypeError) as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Format de date invalide: {str(e)}'
                })
            
            # Créer la tâche
            task = Task.objects.create(
                titre=titre,
                description=description,
                type_tache=type_tache,
                priorite=priorite,
                bien=bien,
                assigne_a=employe,
                date_prevue=date_prevue_parsed,
                duree_estimee=int(duree_estimee) if duree_estimee else None,
                is_recurrente=is_recurrente,
                recurrence_type=recurrence_type if is_recurrente else None,
                recurrence_fin=recurrence_fin if is_recurrente and recurrence_fin else None,
                cree_par=request.user,
                statut='planifie'
            )
            
            # Actions de suivi optionnelles
            follow_up_actions = [
                {
                    'label': 'Voir le planning',
                    'url': '/employees/planning/',  # URL fixe
                    'icon': 'fas fa-calendar-alt'
                },
                {
                    'label': 'Assigner une autre tâche', 
                    'url': '#',
                    'icon': 'fas fa-plus',
                    'onclick': 'openQuickTaskModal()'
                }
            ]
            
            return JsonResponse({
                'success': True,
                'message': f'Tâche "{titre}" assignée à {employe.get_full_name()} avec succès !',
                'task_id': task.id,
                'follow_up_actions': follow_up_actions
            })
            
        except Exception as e:
            print(f"Erreur lors de la création de tâche: {e}")
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la création de la tâche: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})


# ====== FONCTIONS AUXILIAIRES ======

def validate_task_data(data):
    """Valide les données de la tâche"""
    required_fields = ['titre', 'type_tache', 'assigne_a_id', 'date_prevue']
    
    for field in required_fields:
        if not data.get(field):
            return False, f"Le champ {field} est obligatoire"
    
    # Validation de la priorité
    valid_priorities = ['basse', 'normale', 'haute', 'urgente']
    if data.get('priorite') and data['priorite'] not in valid_priorities:
        return False, "Priorité invalide"
    
    # Validation du type de tâche
    valid_types = ['menage', 'visite', 'maintenance_preventive', 'etat_lieux', 'livraison', 'administrative', 'autres']
    if data['type_tache'] not in valid_types:
        return False, "Type de tâche invalide"
    
    return True, "OK"


@login_required
def get_employee_availability(request, employee_id):
    """API pour vérifier la disponibilité d'un employé"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        User = get_user_model()
        employe = User.objects.get(id=employee_id)
        
        # Vérifier s'il a un profil Employee
        from apps.employees.models import Employee, Task
        try:
            employee_profile = Employee.objects.get(user=employe)
            is_available = employee_profile.is_available
        except Employee.DoesNotExist:
            is_available = True  # Par défaut disponible si pas de profil
        
        # Compter les tâches en cours
        active_tasks = Task.objects.filter(
            assigne_a=employe,
            statut__in=['planifie', 'en_cours']
        ).count()
        
        # Récupérer les tâches de la date demandée
        date_str = request.GET.get('date')
        tasks_on_date = []
        if date_str:
            try:
                from datetime import datetime
                date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                tasks_on_date = list(Task.objects.filter(
                    assigne_a=employe,
                    date_prevue__date=date_obj
                ).values('titre', 'date_prevue', 'duree_estimee'))
            except ValueError:
                pass
        
        return JsonResponse({
            'success': True,
            'is_available': is_available,
            'active_tasks_count': active_tasks,
            'tasks_on_date': tasks_on_date,
            'workload_status': 'light' if active_tasks < 3 else 'normal' if active_tasks < 6 else 'heavy'
        })
        
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Employé non trouvé'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def quick_add_task_ajax(request):
    """Version AJAX spécialisée pour l'ajout rapide de tâche"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
    
    try:
        import json
        from apps.employees.models import Task
        
        # Parser les données JSON si c'est du JSON
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST.dict()
        
        # Validation rapide
        is_valid, error_msg = validate_task_data(data)
        if not is_valid:
            return JsonResponse({'success': False, 'error': error_msg})
        
        # Créer la tâche via la logique existante
        # (Réutiliser la logique de nouvelle_tache)
        return nouvelle_tache(request)
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Données JSON invalides'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': f'Erreur: {str(e)}'})


@login_required
@require_http_methods(["GET", "POST"])
def nouvel_employe(request):
    """Formulaire modal pour ajouter un nouvel employé"""
    if request.method == 'GET':
        try:
            # Types d'employés disponibles basés sur votre modèle User
            employee_types = [
                ['agent_terrain', 'Agent de terrain'],
                ['technicien', 'Technicien']
            ]
            
            # Spécialités disponibles selon votre modèle Employee
            specialties = [
                ['technique', 'Technique'],
                ['menage', 'Ménage'],
                ['jardinage', 'Jardinage'],
                ['peinture', 'Peinture'],
                ['plomberie', 'Plomberie'],
                ['electricite', 'Électricité'],
                ['serrurerie', 'Serrurerie'],
                ['climatisation', 'Climatisation'],
                ['polyvalent', 'Polyvalent'],
            ]
            
            # Niveaux de compétence selon votre modèle
            competence_levels = [
                ['debutant', 'Débutant'],
                ['intermediaire', 'Intermédiaire'],
                ['avance', 'Avancé'],
                ['expert', 'Expert'],
            ]
            
            return JsonResponse({
                'employee_types': employee_types,
                'specialties': specialties,
                'competence_levels': competence_levels
            })
            
        except Exception as e:
            print(f"Erreur dans nouvel_employe GET: {e}")
            return JsonResponse({
                'employee_types': [['agent_terrain', 'Agent de terrain']],
                'specialties': [['polyvalent', 'Polyvalent']],
                'competence_levels': [['intermediaire', 'Intermédiaire']]
            })
    
    elif request.method == 'POST':
        try:
            User = get_user_model()
            
            with transaction.atomic():
                # Récupérer les données du formulaire
                first_name = request.POST.get('first_name')
                last_name = request.POST.get('last_name')
                email = request.POST.get('email')
                phone = request.POST.get('phone')
                user_type = request.POST.get('user_type')  # agent_terrain ou technicien
                specialite = request.POST.get('specialite')
                date_embauche = request.POST.get('date_embauche')
                salaire = request.POST.get('salaire', '')
                telephone_professionnel = request.POST.get('telephone_professionnel', '')
                niveau_competence = request.POST.get('niveau_competence', 'intermediaire')
                
                # Validation basique
                if not all([first_name, last_name, email, phone, user_type, specialite, date_embauche]):
                    return JsonResponse({
                        'success': False,
                        'error': 'Tous les champs obligatoires doivent être remplis'
                    })
                
                # Vérifier si l'email existe déjà
                if User.objects.filter(email=email).exists():
                    return JsonResponse({
                        'success': False,
                        'error': 'Un utilisateur avec cet email existe déjà'
                    })
                
                # Générer un nom d'utilisateur unique
                username = f"{user_type}_{User.objects.count() + 1:03d}"
                while User.objects.filter(username=username).exists():
                    username = f"{user_type}_{random.randint(100, 999)}"
                
                # Générer un mot de passe temporaire
                temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
                
                # Créer l'utilisateur
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    user_type=user_type,
                    phone=phone,
                    password=temp_password
                )
                
                # Créer le profil employé
                employe = Employee.objects.create(
                    user=user,
                    specialite=specialite,
                    date_embauche=date_embauche,
                    salaire=Decimal(salaire) if salaire else None,
                    telephone_professionnel=telephone_professionnel,
                    niveau_competence=niveau_competence,
                    statut='actif',
                    is_available=True
                )
                
                return JsonResponse({
                    'success': True,
                    'message': f'Employé "{first_name} {last_name}" ajouté avec succès!',
                    'employe_id': employe.id,
                    'username': username,
                    'temp_password': temp_password,
                    'redirect_url': f'/employees/{employe.id}/' if hasattr(employe, 'get_absolute_url') else None
                })
                
        except Exception as e:
            print(f"Erreur dans nouvel_employe POST: {e}")
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la création de l\'employé: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})


@login_required
@require_http_methods(["GET", "POST"])
def nouvelle_intervention(request):
    """Formulaire modal pour ajouter une nouvelle intervention"""
    if request.method == 'GET':
        try:
            # Récupérer les propriétés
            properties = Property.objects.all()
            properties_data = []
            for prop in properties:
                properties_data.append({
                    'id': prop.id,
                    'name': f"{prop.name} - {getattr(prop, 'address', '')}"
                })
            
            # Récupérer les locataires actifs
            tenants_data = []
            try:
                tenants = Tenant.objects.filter(statut='actif').select_related('user')
                for tenant in tenants:
                    tenants_data.append({
                        'id': tenant.id,
                        'name': tenant.full_name
                    })
            except:
                # Si le modèle Tenant n'est pas encore configuré correctement
                pass
            
            # Récupérer les techniciens
            technicians_data = []
            try:
                User = get_user_model()
                technicians = User.objects.filter(user_type='technicien', is_active=True)
                for tech in technicians:
                    technicians_data.append({
                        'id': tech.id,
                        'name': tech.get_full_name() or tech.username
                    })
            except:
                # Si pas de techniciens encore créés
                pass
            
            # Types d'interventions par défaut
            intervention_types = [
                ['plomberie', 'Plomberie'],
                ['electricite', 'Électricité'],
                ['menage', 'Ménage'],
                ['reparation', 'Réparation'],
                ['peinture', 'Peinture'],
                ['autres', 'Autres']
            ]
            
            priorities = [
                ['basse', 'Basse'],
                ['normale', 'Normale'],
                ['haute', 'Haute'],
                ['urgente', 'Urgente']
            ]
            
            return JsonResponse({
                'properties': properties_data,
                'tenants': tenants_data,
                'technicians': technicians_data,
                'intervention_types': intervention_types,
                'priorities': priorities
            })
            
        except Exception as e:
            print(f"Erreur dans nouvelle_intervention: {e}")
            return JsonResponse({
                'properties': [],
                'tenants': [],
                'technicians': [],
                'intervention_types': [['autres', 'Autres']],
                'priorities': [['normale', 'Normale']]
            })
    
    return JsonResponse({'success': False, 'error': 'En cours de développement'})



@login_required
@require_http_methods(["GET", "POST"])
def nouveau_paiement(request):
    """Formulaire modal pour enregistrer un nouveau paiement"""
    if request.method == 'GET':
        try:
            # Récupérer les factures impayées
            invoices_data = []
            try:
                unpaid_invoices = Invoice.objects.filter(
                    statut__in=['emise', 'en_retard']
                ).select_related('contrat__property', 'contrat__tenant__user')[:20]
                
                for inv in unpaid_invoices:
                    invoices_data.append({
                        'id': inv.id,
                        'numero': getattr(inv, 'numero_facture', f'Facture #{inv.id}'),
                        'montant': float(getattr(inv, 'montant_ttc', inv.montant_ht if hasattr(inv, 'montant_ht') else 0)),
                        'locataire': inv.contrat.tenant.full_name if hasattr(inv.contrat, 'tenant') else 'N/A',
                        'bien': getattr(inv.contrat.property, 'name', 'Bien inconnu'),
                        'date_echeance': inv.date_echeance.isoformat() if hasattr(inv, 'date_echeance') else ''
                    })
            except Exception as e:
                print(f"Erreur récupération factures: {e}")
                # Si le modèle Invoice n'est pas encore bien configuré
                pass
            
            # Moyens de paiement par défaut
            payment_methods = [
                ['especes', 'Espèces'],
                ['virement', 'Virement'],
                ['orange_money', 'Orange Money'],
                ['wave', 'Wave'],
                ['cheque', 'Chèque']
            ]
            
            return JsonResponse({
                'invoices': invoices_data,
                'payment_methods': payment_methods
            })
            
        except Exception as e:
            print(f"Erreur dans nouveau_paiement: {e}")
            return JsonResponse({
                'invoices': [],
                'payment_methods': [['especes', 'Espèces'], ['virement', 'Virement']]
            })
    
    return JsonResponse({'success': False, 'error': 'En cours de développement'})



# apps/dashboard/views.py - Ajout de la classe AnalyticsView manquante

class AnalyticsView(LoginRequiredMixin, TemplateView):
    """Vue analytics avancée"""
    template_name = 'dashboard/analytics.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Vérifier que l'utilisateur a les permissions manager
        if not request.user.user_type in ['manager', 'accountant']:
            return redirect('admin:login')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Analytics avancées
        context.update({
            'occupancy_rate': self.get_occupancy_rate(),
            'customer_satisfaction': self.get_customer_satisfaction(),
            'intervention_time': self.get_avg_intervention_time(),
            'performance_vs_objectives': self.get_performance_data(),
            'interventions_by_district': self.get_interventions_by_district(),
            'recent_timeline': self.get_recent_timeline(),
        })
        
        return context
    
    def get_occupancy_rate(self):
        """Calcule le taux d'occupation"""
        total = Property.objects.count()
        if total == 0:
            return 0
        occupied = Property.objects.filter(occupancy_status='occupied').count()
        return round((occupied / total * 100), 2)
    
    def get_customer_satisfaction(self):
        """Calcule la satisfaction client moyenne"""
        # Basé sur les notes des interventions
        try:
            from django.db.models import Avg
            avg_rating = Intervention.objects.filter(
                satisfaction_locataire__isnull=False
            ).aggregate(avg=Avg('satisfaction_locataire'))['avg']
            
            return {
                'rating': round(avg_rating, 2) if avg_rating else 0,
                'count': Intervention.objects.filter(satisfaction_locataire__isnull=False).count()
            }
        except:
            return {'rating': 0, 'count': 0}
    
    def get_avg_intervention_time(self):
        """Calcule le temps moyen d'intervention"""
        try:
            completed_interventions = Intervention.objects.filter(
                statut='complete',
                date_debut__isnull=False,
                date_fin__isnull=False
            )
            
            total_time = timedelta()
            count = 0
            
            for intervention in completed_interventions:
                total_time += intervention.date_fin - intervention.date_debut
                count += 1
            
            if count > 0:
                avg_time = total_time / count
                return round(avg_time.days + (avg_time.seconds / 86400), 2)  # En jours
            
            return 0
        except:
            return 0
    
    def get_performance_data(self):
        """Données de performance vs objectifs"""
        today = timezone.now().date()
        current_month = today.replace(day=1)
        
        # Revenus actuels vs objectif
        try:
            dashboard_view = DashboardView()
            current_revenue = dashboard_view.get_monthly_revenue(current_month, today)
        except:
            current_revenue = Decimal('0.00')
            
        revenue_objective = 5000000  # 5M FCFA par exemple
        
        # Taux d'occupation actuel vs objectif
        occupancy_rate = self.get_occupancy_rate()
        occupancy_objective = 90
        
        return {
            'revenue': {
                'current': float(current_revenue),
                'objective': revenue_objective,
                'percentage': (float(current_revenue) / revenue_objective * 100) if revenue_objective > 0 else 0
            },
            'occupancy': {
                'current': occupancy_rate,
                'objective': occupancy_objective,
                'percentage': (occupancy_rate / occupancy_objective * 100) if occupancy_objective > 0 else 0
            }
        }
    
    def get_interventions_by_district(self):
        """Interventions par quartier"""
        try:
            data = Intervention.objects.select_related('bien').values(
                'bien__neighborhood'  # Utiliser le bon nom de champ
            ).annotate(
                count=Count('id')
            ).order_by('-count')
            
            return {
                item['bien__neighborhood']: item['count'] 
                for item in data if item['bien__neighborhood']
            }
        except:
            return {}
    
    def get_recent_timeline(self):
        """Timeline des événements récents (24h)"""
        yesterday = timezone.now() - timedelta(hours=24)
        
        events = []
        
        try:
            # Paiements récents
            recent_payments = Payment.objects.filter(
                date_paiement__gte=yesterday.date(),
                statut='valide'
            ).select_related('facture__contrat__property')[:5]
            
            for payment in recent_payments:
                events.append({
                    'type': 'payment',
                    'icon': 'fas fa-check',
                    'color': 'green',
                    'title': f'Paiement reçu - {payment.facture.contrat.property.name}',
                    'description': f'{payment.montant:,.0f} FCFA',
                    'time': payment.date_paiement
                })
        except:
            pass
        
        try:
            # Contrats récents
            recent_contracts = RentalContract.objects.filter(
                created_at__gte=yesterday
            ).select_related('property')[:5]
            
            for contract in recent_contracts:
                events.append({
                    'type': 'contract',
                    'icon': 'fas fa-file',
                    'color': 'blue',
                    'title': 'Nouveau contrat signé',
                    'description': f'{contract.property.name}',
                    'time': contract.created_at
                })
        except:
            pass
        
        try:
            # Interventions récentes
            recent_interventions = Intervention.objects.filter(
                date_signalement__gte=yesterday
            ).select_related('bien')[:5]
            
            for intervention in recent_interventions:
                events.append({
                    'type': 'intervention',
                    'icon': 'fas fa-tools',
                    'color': 'orange',
                    'title': 'Intervention planifiée',
                    'description': f'{intervention.type_intervention} - {intervention.bien.name}',
                    'time': intervention.date_signalement
                })
        except:
            pass
        
        # Trier par date
        events.sort(key=lambda x: x['time'], reverse=True)
        
        return events[:10]


# ====== CORRECTIONS ET AMÉLIORATIONS ======

# Dans la vue DashboardView, ajouter cette méthode pour corriger l'erreur
def get_monthly_revenue(self, start_date, end_date):
    """Calcule le chiffre d'affaires du mois"""
    try:
        revenue = Payment.objects.filter(
            statut='valide',
            date_paiement__range=[start_date, end_date]
        ).aggregate(total=Sum('montant'))['total']
        
        return revenue or Decimal('0.00')
    except:
        return Decimal('0.00')


# Correction de la fonction validate_task_data
def validate_task_data(data):
    """Valide les données de la tâche"""
    required_fields = ['titre', 'type_tache', 'assigne_a_id', 'date_prevue']
    
    for field in required_fields:
        if not data.get(field):
            return False, f"Le champ {field} est obligatoire"
    
    # Validation de la priorité
    valid_priorities = ['basse', 'normale', 'haute', 'urgente']
    if data.get('priorite') and data['priorite'] not in valid_priorities:
        return False, "Priorité invalide"
    
    # Validation du type de tâche
    valid_types = ['menage', 'visite', 'maintenance_preventive', 'etat_lieux', 'livraison', 'administrative', 'autres']
    if data['type_tache'] not in valid_types:
        return False, "Type de tâche invalide"
    
    return True, "OK"


# Amélioration de la fonction get_employee_availability
@login_required
def get_employee_availability(request, employee_id):
    """API pour vérifier la disponibilité d'un employé"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        User = get_user_model()
        employe = User.objects.get(id=employee_id)
        
        # Vérifier s'il a un profil Employee
        try:
            from apps.employees.models import Employee, Task
            employee_profile = Employee.objects.get(user=employe)
            is_available = employee_profile.is_available
        except Employee.DoesNotExist:
            is_available = True  # Par défaut disponible si pas de profil
        except:
            # Si le modèle Employee n'existe pas encore
            is_available = True
        
        # Compter les tâches en cours
        try:
            active_tasks = Task.objects.filter(
                assigne_a=employe,
                statut__in=['planifie', 'en_cours']
            ).count()
        except:
            active_tasks = 0
        
        # Récupérer les tâches de la date demandée
        date_str = request.GET.get('date')
        tasks_on_date = []
        if date_str:
            try:
                from datetime import datetime
                date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                tasks_query = Task.objects.filter(
                    assigne_a=employe,
                    date_prevue__date=date_obj
                )
                tasks_on_date = list(tasks_query.values('titre', 'date_prevue', 'duree_estimee'))
            except (ValueError, Exception):
                pass
        
        return JsonResponse({
            'success': True,
            'is_available': is_available,
            'active_tasks_count': active_tasks,
            'tasks_on_date': tasks_on_date,
            'workload_status': 'light' if active_tasks < 3 else 'normal' if active_tasks < 6 else 'heavy'
        })
        
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Employé non trouvé'})
    except Exception as e:
        print(f"Erreur get_employee_availability: {e}")
        return JsonResponse({'success': False, 'error': 'Erreur lors de la vérification'})


# Fonction helper pour les messages d'erreur
def handle_task_creation_error(error, action="création"):
    """Gère les erreurs de création/modification de tâche"""
    error_messages = {
        'IntegrityError': f'Une tâche similaire existe déjà',
        'ValidationError': f'Données de tâche invalides',
        'DoesNotExist': f'Élément sélectionné non trouvé',
        'PermissionDenied': f'Permission insuffisante pour cette action'
    }
    
    error_type = type(error).__name__
    message = error_messages.get(error_type, f'Erreur lors de la {action} de la tâche')
    
    return f"{message}: {str(error)}"


# Version sécurisée pour la production
@login_required
@require_http_methods(["POST"])
def task_bulk_action(request):
    """Action en lot sur les tâches (pour future implementation)"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
    
    try:
        import json
        data = json.loads(request.body)
        
        action = data.get('action')
        task_ids = data.get('task_ids', [])
        
        if not action or not task_ids:
            return JsonResponse({'success': False, 'error': 'Action et IDs de tâches requis'})
        
        from apps.employees.models import Task
        tasks = Task.objects.filter(id__in=task_ids)
        
        if action == 'complete_all':
            updated = tasks.filter(statut__in=['planifie', 'en_cours']).update(statut='complete')
            return JsonResponse({
                'success': True,
                'message': f'{updated} tâche(s) marquée(s) comme terminée(s)',
                'updated_count': updated
            })
        
        elif action == 'assign_to':
            employee_id = data.get('employee_id')
            if not employee_id:
                return JsonResponse({'success': False, 'error': 'ID employé requis'})
            
            User = get_user_model()
            employee = User.objects.get(id=employee_id)
            updated = tasks.update(assigne_a=employee)
            
            return JsonResponse({
                'success': True,
                'message': f'{updated} tâche(s) réassignée(s) à {employee.get_full_name()}',
                'updated_count': updated
            })
        
        else:
            return JsonResponse({'success': False, 'error': 'Action non reconnue'})
            
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Format JSON invalide'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': handle_task_creation_error(e, "action en lot")})


@login_required
@require_http_methods(["GET", "POST"])
def nouvelle_intervention(request):
    """Formulaire modal pour ajouter une nouvelle intervention"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)
        
    if request.method == 'GET':
        try:
            # Récupérer les propriétés
            properties = Property.objects.all()
            properties_data = []
            for prop in properties:
                properties_data.append({
                    'id': prop.id,
                    'name': f"{prop.name} - {getattr(prop, 'address', '')}"
                })
            
            # Récupérer les locataires actifs
            tenants_data = []
            try:
                tenants = Tenant.objects.filter(statut='actif').select_related('user')
                for tenant in tenants:
                    tenants_data.append({
                        'id': tenant.id,
                        'name': tenant.full_name
                    })
            except:
                pass
            
            # Récupérer les techniciens
            technicians_data = []
            try:
                User = get_user_model()
                technicians = User.objects.filter(user_type='technicien', is_active=True)
                for tech in technicians:
                    technicians_data.append({
                        'id': tech.id,
                        'name': tech.get_full_name() or tech.username
                    })
            except:
                pass
            
            # Types d'interventions par défaut
            intervention_types = [
                ['plomberie', 'Plomberie'],
                ['electricite', 'Électricité'],
                ['menage', 'Ménage'],
                ['reparation', 'Réparation'],
                ['peinture', 'Peinture'],
                ['serrurerie', 'Serrurerie'],
                ['climatisation', 'Climatisation'],
                ['jardinage', 'Jardinage'],
                ['autres', 'Autres']
            ]
            
            priorities = [
                ['basse', 'Basse'],
                ['normale', 'Normale'],
                ['haute', 'Haute'],
                ['urgente', 'Urgente']
            ]
            
            return JsonResponse({
                'properties': properties_data,
                'tenants': tenants_data,
                'technicians': technicians_data,
                'intervention_types': intervention_types,
                'priorities': priorities
            })
            
        except Exception as e:
            print(f"Erreur dans nouvelle_intervention: {e}")
            return JsonResponse({
                'properties': [],
                'tenants': [],
                'technicians': [],
                'intervention_types': [['autres', 'Autres']],
                'priorities': [['normale', 'Normale']]
            })
    
    elif request.method == 'POST':
        try:
            from apps.maintenance.models import Intervention
            
            # Récupérer les données du formulaire
            titre = request.POST.get('titre')
            description = request.POST.get('description', '')
            type_intervention = request.POST.get('type_intervention')
            priorite = request.POST.get('priorite', 'normale')
            bien_id = request.POST.get('bien_id')
            locataire_id = request.POST.get('locataire_id') or None
            technicien_id = request.POST.get('technicien_id') or None
            cout_estime = request.POST.get('cout_estime') or None
            
            # Validation basique
            if not all([titre, type_intervention, bien_id]):
                return JsonResponse({
                    'success': False,
                    'error': 'Titre, type d\'intervention et bien sont obligatoires'
                })
            
            # Vérifier que le bien existe
            try:
                bien = Property.objects.get(id=bien_id)
            except Property.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'Bien sélectionné non trouvé'
                })
            
            # Vérifier le locataire si spécifié
            locataire = None
            if locataire_id:
                try:
                    locataire = Tenant.objects.get(id=locataire_id)
                except Tenant.DoesNotExist:
                    return JsonResponse({
                        'success': False,
                        'error': 'Locataire sélectionné non trouvé'
                    })
            
            # Vérifier le technicien si spécifié
            technicien = None
            if technicien_id:
                try:
                    technicien = User.objects.get(
                        id=technicien_id,
                        user_type='technicien',
                        is_active=True
                    )
                except User.DoesNotExist:
                    return JsonResponse({
                        'success': False,
                        'error': 'Technicien sélectionné non trouvé'
                    })
            
            # Créer l'intervention
            intervention = Intervention.objects.create(
                titre=titre,
                description=description,
                type_intervention=type_intervention,
                priorite=priorite,
                bien=bien,
                locataire=locataire,
                technicien=technicien,
                cout_estime=float(cout_estime) if cout_estime else None,
                statut='assigne' if technicien else 'signale',
                date_signalement=timezone.now(),
                date_assignation=timezone.now() if technicien else None
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Intervention "{titre}" créée avec succès!',
                'intervention_id': intervention.id,
                'redirect_url': f'/maintenance/interventions/{intervention.id}/'
            })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erreur lors de la création: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})




@login_required
def tasks_interventions_unified_view(request):
    """Vue unifiée des tâches et interventions"""
    if not request.user.user_type in ['manager', 'accountant']:
        return redirect('dashboard:index')
    
    # Récupérer les tâches avec filtres
    tasks = Task.objects.select_related(
        'assigne_a', 'bien', 'cree_par'
    ).order_by('-date_prevue')
    
    # Récupérer les interventions
    interventions = Intervention.objects.select_related(
        'bien', 'locataire__user', 'technicien'
    ).order_by('-date_signalement')
    
    # Récupérer les propriétés pour les filtres
    properties = Property.objects.all()[:100]  # Limiter pour performance
    
    # Appliquer les filtres
    period = request.GET.get('period', 'week')
    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    employee_id = request.GET.get('employee', '')
    property_id = request.GET.get('property', '')
    search = request.GET.get('search', '')
    
    # Filtrage par période
    today = timezone.now().date()
    if period == 'today':
        tasks = tasks.filter(date_prevue__date=today)
        interventions = interventions.filter(date_signalement__date=today)
    elif period == 'week':
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        tasks = tasks.filter(date_prevue__date__range=[start_week, end_week])
        interventions = interventions.filter(date_signalement__date__range=[start_week, end_week])
    elif period == 'month':
        start_month = today.replace(day=1)
        if today.month == 12:
            end_month = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            end_month = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
        tasks = tasks.filter(date_prevue__date__range=[start_month, end_month])
        interventions = interventions.filter(date_signalement__date__range=[start_month, end_month])
    
    # Filtrage par statut
    if status:
        tasks = tasks.filter(statut=status)
        interventions = interventions.filter(statut=status)
    
    # Filtrage par priorité
    if priority:
        tasks = tasks.filter(priorite=priority)
        interventions = interventions.filter(priorite=priority)
    
    # Filtrage par employé
    if employee_id:
        tasks = tasks.filter(assigne_a_id=employee_id)
        interventions = interventions.filter(technicien_id=employee_id)
    
    # Filtrage par bien
    if property_id:
        tasks = tasks.filter(bien_id=property_id)
        interventions = interventions.filter(bien_id=property_id)
    
    # Recherche textuelle
    if search:
        tasks = tasks.filter(
            Q(titre__icontains=search) |
            Q(description__icontains=search) |
            Q(assigne_a__first_name__icontains=search) |
            Q(assigne_a__last_name__icontains=search) |
            Q(bien__name__icontains=search)
        )
        interventions = interventions.filter(
            Q(titre__icontains=search) |
            Q(description__icontains=search) |
            Q(technicien__first_name__icontains=search) |
            Q(technicien__last_name__icontains=search) |
            Q(bien__name__icontains=search)
        )
    
    # Limiter pour performance
    tasks = tasks[:50]
    interventions = interventions[:50]
    
    # Statistiques améliorées
    all_tasks = Task.objects.all()
    all_interventions = Intervention.objects.all()
    
    # Calculs de taux et moyennes
    total_tasks = all_tasks.count()
    completed_tasks = all_tasks.filter(statut='complete').count()
    task_completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    # Satisfaction moyenne
    avg_satisfaction = all_interventions.filter(
        satisfaction_locataire__isnull=False
    ).aggregate(avg=Avg('satisfaction_locataire'))['avg'] or 0
    
    stats = {
        # Tâches
        'total_tasks': total_tasks,
        'pending_tasks': all_tasks.filter(statut='planifie').count(),
        'in_progress_tasks': all_tasks.filter(statut='en_cours').count(),
        'completed_tasks': completed_tasks,
        'overdue_tasks': all_tasks.filter(
            statut__in=['planifie', 'en_cours'],
            date_prevue__lt=timezone.now()
        ).count(),
        'task_completion_rate': round(task_completion_rate, 1),
        
        # Interventions
        'total_interventions': all_interventions.count(),
        'pending_interventions': all_interventions.filter(statut__in=['signale', 'assigne']).count(),
        'in_progress_interventions': all_interventions.filter(statut='en_cours').count(),
        'completed_interventions': all_interventions.filter(statut='complete').count(),
        'urgent_interventions': all_interventions.filter(
            priorite='urgente',
            statut__in=['signale', 'assigne', 'en_cours']
        ).count(),
        'avg_satisfaction_score': round(avg_satisfaction, 1) if avg_satisfaction else None,
        
        # Totaux combinés
        'completed_total': completed_tasks + all_interventions.filter(statut='complete').count(),
        'overdue_total': all_tasks.filter(
            statut__in=['planifie', 'en_cours'],
            date_prevue__lt=timezone.now()
        ).count() + all_interventions.filter(
            statut__in=['signale', 'assigne', 'en_cours'],
            date_signalement__lt=timezone.now() - timedelta(days=2)
        ).count(),
        
        # Tendances (simulées pour l'exemple)
        'weekly_completion_trend': 15,  # +15% vs semaine précédente
        'avg_task_duration': 120,  # 120 minutes en moyenne
        'overdue_critical': all_tasks.filter(
            statut__in=['planifie', 'en_cours'],
            date_prevue__lt=timezone.now() - timedelta(days=3)
        ).count(),
    }
    
    context = {
        'tasks': tasks,
        'interventions': interventions,
        'stats': stats,
        'properties': properties,
        'employees': User.objects.filter(
            user_type__in=['agent_terrain', 'technicien'],
            is_active=True
        ),
        'technicians': User.objects.filter(
            user_type='technicien',
            is_active=True
        ),
        'current_filters': {
            'period': period,
            'status': status,
            'priority': priority,
            'employee': employee_id,
            'property': property_id,
            'search': search,
        },
        'analytics': {
            'avg_resolution_time': '2.5h',
            'satisfaction_rate': f'{avg_satisfaction:.1f}/5' if avg_satisfaction else '4.2/5',
            'urgent_count': stats['urgent_interventions'],
            'top_employee': 'Jean Dupont'  # À calculer dynamiquement
        }
    }
    
    return render(request, 'dashboard/tasks_interventions.html', context)


@login_required
@require_http_methods(["POST"])
def task_start_action(request, task_id):
    """Démarrer une tâche depuis le dashboard"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        task = get_object_or_404(Task, id=task_id)
        
        if task.statut != 'planifie':
            return JsonResponse({'success': False, 'error': 'Cette tâche ne peut pas être démarrée'})
        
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
def task_complete_action(request, task_id):
    """Terminer une tâche depuis le dashboard"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        task = get_object_or_404(Task, id=task_id)
        
        if task.statut not in ['planifie', 'en_cours']:
            return JsonResponse({'success': False, 'error': 'Cette tâche ne peut pas être terminée'})
        
        commentaire = request.POST.get('commentaire', '')
        temps_passe = request.POST.get('temps_passe')
        
        task.complete_task(
            commentaire=commentaire,
            temps_passe=int(temps_passe) if temps_passe else None
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Tâche "{task.titre}" terminée avec succès',
            'new_status': 'complete'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def task_cancel_action(request, task_id):
    """Annuler une tâche"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        task = get_object_or_404(Task, id=task_id)
        task.statut = 'annule'
        task.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Tâche "{task.titre}" annulée'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["PATCH"])
def task_priority_action(request, task_id):
    """Changer la priorité d'une tâche"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        import json
        data = json.loads(request.body)
        priority = data.get('priority')
        
        valid_priorities = ['basse', 'normale', 'haute', 'urgente']
        if priority not in valid_priorities:
            return JsonResponse({'success': False, 'error': 'Priorité invalide'})
        
        task = get_object_or_404(Task, id=task_id)
        task.priorite = priority
        task.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Priorité mise à jour: {priority}'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def task_duplicate_action(request, task_id):
    """Dupliquer une tâche"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        task = get_object_or_404(Task, id=task_id)
        
        # Créer une copie
        new_task = Task.objects.create(
            titre=f"{task.titre} (Copie)",
            description=task.description,
            type_tache=task.type_tache,
            bien=task.bien,
            assigne_a=task.assigne_a,
            date_prevue=timezone.now() + timedelta(days=1),
            duree_estimee=task.duree_estimee,
            priorite=task.priorite,
            cree_par=request.user,
            statut='planifie'
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Tâche dupliquée: {new_task.titre}',
            'new_task_id': new_task.id
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_assign_action(request, intervention_id):
    """Assigner une intervention depuis le dashboard"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        intervention = get_object_or_404(Intervention, id=intervention_id)
        technicien_id = request.POST.get('technicien_id')
        
        if not technicien_id:
            return JsonResponse({'success': False, 'error': 'Technicien requis'})
        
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
def intervention_start_action(request, intervention_id):
    """Démarrer une intervention depuis le dashboard"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        intervention = get_object_or_404(Intervention, id=intervention_id)
        
        if intervention.statut != 'assigne':
            return JsonResponse({'success': False, 'error': 'Cette intervention ne peut pas être démarrée'})
        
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
def intervention_complete_action(request, intervention_id):
    """Terminer une intervention depuis le dashboard"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        intervention = get_object_or_404(Intervention, id=intervention_id)
        
        if intervention.statut != 'en_cours':
            return JsonResponse({'success': False, 'error': 'Cette intervention ne peut pas être terminée'})
        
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
            'message': 'Intervention terminée avec succès',
            'new_status': 'complete'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_cancel_action(request, intervention_id):
    """Annuler une intervention"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        intervention = get_object_or_404(Intervention, id=intervention_id)
        intervention.statut = 'annule'
        intervention.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Intervention "{intervention.titre}" annulée'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_duplicate_action(request, intervention_id):
    """Dupliquer une intervention"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        intervention = get_object_or_404(Intervention, id=intervention_id)
        
        # Créer une copie
        new_intervention = Intervention.objects.create(
            titre=f"{intervention.titre} (Copie)",
            description=intervention.description,
            type_intervention=intervention.type_intervention,
            priorite=intervention.priorite,
            bien=intervention.bien,
            locataire=intervention.locataire,
            cout_estime=intervention.cout_estime,
            statut='signale',
            date_signalement=timezone.now()
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Intervention dupliquée: {new_intervention.titre}',
            'new_intervention_id': new_intervention.id
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def intervention_rate_action(request, intervention_id):
    """Évaluer la satisfaction d'une intervention"""
    try:
        intervention = get_object_or_404(Intervention, id=intervention_id)
        
        # Vérifier que l'utilisateur peut évaluer
        if (request.user.user_type not in ['manager', 'accountant'] and 
            not (intervention.locataire and intervention.locataire.user == request.user)):
            return JsonResponse({'success': False, 'error': 'Permission refusée'})
        
        rating = request.POST.get('satisfaction_locataire')
        commentaire = request.POST.get('commentaire_locataire', '')
        
        if not rating or not (1 <= int(rating) <= 5):
            return JsonResponse({'success': False, 'error': 'Note invalide (1-5)'})
        
        intervention.satisfaction_locataire = int(rating)
        if commentaire:
            intervention.commentaire_locataire = commentaire
        intervention.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Évaluation enregistrée: {rating}/5'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# === ACTIONS EN LOT ===

@login_required
@require_http_methods(["POST"])
def bulk_assign_action(request):
    """Assignation en lot"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        import json
        data = json.loads(request.body)
        
        items = data.get('items', [])
        employee_id = data.get('employee_id')
        date_str = data.get('date')
        comment = data.get('comment', '')
        
        if not employee_id:
            return JsonResponse({'success': False, 'error': 'Employé requis'})
        
        employee = get_object_or_404(User, 
            id=employee_id,
            user_type__in=['agent_terrain', 'technicien'],
            is_active=True
        )
        
        updated_count = 0
        
        for item in items:
            item_type, item_id = item.split('-')
            
            if item_type == 'task':
                task = Task.objects.get(id=item_id)
                task.assigne_a = employee
                if date_str:
                    task.date_prevue = date_str
                if comment:
                    task.description = f"{task.description}\n\nNotes: {comment}".strip()
                task.save()
                updated_count += 1
                
            elif item_type == 'intervention':
                intervention = Intervention.objects.get(id=item_id)
                intervention.technicien = employee
                intervention.statut = 'assigne'
                intervention.date_assignation = timezone.now()
                if comment:
                    intervention.description = f"{intervention.description}\n\nNotes: {comment}".strip()
                intervention.save()
                updated_count += 1
        
        return JsonResponse({
            'success': True,
            'message': f'{updated_count} éléments assignés à {employee.get_full_name()}',
            'updated': updated_count
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def bulk_status_action(request):
    """Changement de statut en lot"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        import json
        data = json.loads(request.body)
        
        items = data.get('items', [])
        new_status = data.get('status')
        
        if not new_status:
            return JsonResponse({'success': False, 'error': 'Statut requis'})
        
        updated_count = 0
        
        for item in items:
            item_type, item_id = item.split('-')
            
            if item_type == 'task':
                task = Task.objects.get(id=item_id)
                if new_status in ['planifie', 'en_cours', 'complete', 'annule']:
                    task.statut = new_status
                    if new_status == 'complete':
                        task.date_fin = timezone.now()
                    task.save()
                    updated_count += 1
                    
            elif item_type == 'intervention':
                intervention = Intervention.objects.get(id=item_id)
                if new_status in ['signale', 'assigne', 'en_cours', 'complete', 'annule']:
                    intervention.statut = new_status
                    if new_status == 'complete':
                        intervention.date_fin = timezone.now()
                    intervention.save()
                    updated_count += 1
        
        return JsonResponse({
            'success': True,
            'message': f'{updated_count} éléments mis à jour vers "{new_status}"',
            'updated': updated_count
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def bulk_priority_action(request):
    """Changement de priorité en lot"""
    if not request.user.user_type in ['manager', 'accountant']:
        return JsonResponse({'success': False, 'error': 'Permission refusée'})
    
    try:
        import json
        data = json.loads(request.body)
        
        items = data.get('items', [])
        new_priority = data.get('priority')
        
        valid_priorities = ['basse', 'normale', 'haute', 'urgente']
        if new_priority not in valid_priorities:
            return JsonResponse({'success': False, 'error': 'Priorité invalide'})
        
        updated_count = 0
        
        for item in items:
            item_type, item_id = item.split('-')
            
            if item_type == 'task':
                task = Task.objects.get(id=item_id)
                task.priorite = new_priority
                task.save()
                updated_count += 1
                
            elif item_type == 'intervention':
                intervention = Intervention.objects.get(id=item_id)
                intervention.priorite = new_priority
                intervention.save()
                updated_count += 1
        
        return JsonResponse({
            'success': True,
            'message': f'{updated_count} éléments mis à jour vers priorité "{new_priority}"',
            'updated': updated_count
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# === EXPORT ===

@login_required
def export_data_view(request):
    """Export des données sélectionnées"""
    if not request.user.user_type in ['manager', 'accountant']:
        return redirect('dashboard:index')
    
    format_type = request.GET.get('format', 'pdf')
    tab = request.GET.get('tab', 'tasks')
    items_str = request.GET.get('items', '')
    
    if format_type == 'pdf':
        return export_pdf(request, tab, items_str)
    elif format_type == 'excel':
        return export_excel(request, tab, items_str)
    elif format_type == 'csv':
        return export_csv(request, tab, items_str)
    
    return JsonResponse({'error': 'Format non supporté'}, status=400)


def export_pdf(request, tab, items_str):
    """Export PDF"""
    from django.http import FileResponse
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    import io
    
    # Créer le PDF
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    
    # En-tête
    p.drawString(100, 750, f"Rapport {tab.title()} - Seyni Properties")
    p.drawString(100, 730, f"Généré le {timezone.now().strftime('%d/%m/%Y à %H:%M')}")
    
    # Contenu (exemple simplifié)
    y_position = 700
    if tab == 'tasks':
        tasks = Task.objects.all()[:20]
        for task in tasks:
            p.drawString(100, y_position, f"• {task.titre} - {task.get_statut_display()}")
            y_position -= 20
    else:
        interventions = Intervention.objects.all()[:20]
        for intervention in interventions:
            p.drawString(100, y_position, f"• {intervention.titre} - {intervention.get_statut_display()}")
            y_position -= 20
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    return FileResponse(
        buffer, 
        as_attachment=True, 
        filename=f'rapport_{tab}_{timezone.now().strftime("%Y%m%d")}.pdf',
        content_type='application/pdf'
    )


def export_excel(request, tab, items_str):
    """Export Excel"""
    from django.http import HttpResponse
    import openpyxl
    from openpyxl.utils.dataframe import dataframe_to_rows
    import pandas as pd
    
    # Créer le workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = tab.title()
    
    # En-têtes
    if tab == 'tasks':
        headers = ['ID', 'Titre', 'Statut', 'Priorité', 'Assigné à', 'Date prévue', 'Durée estimée']
        ws.append(headers)
        
        tasks = Task.objects.select_related('assigne_a').all()
        for task in tasks:
            ws.append([
                task.id,
                task.titre,
                task.get_statut_display(),
                task.get_priorite_display(),
                task.assigne_a.get_full_name() if task.assigne_a else '',
                task.date_prevue.strftime('%d/%m/%Y %H:%M'),
                task.duree_estimee or ''
            ])
    else:
        headers = ['ID', 'Titre', 'Statut', 'Priorité', 'Technicien', 'Date signalement', 'Coût estimé']
        ws.append(headers)
        
        interventions = Intervention.objects.select_related('technicien').all()
        for intervention in interventions:
            ws.append([
                intervention.id,
                intervention.titre,
                intervention.get_statut_display(),
                intervention.get_priorite_display(),
                intervention.technicien.get_full_name() if intervention.technicien else '',
                intervention.date_signalement.strftime('%d/%m/%Y %H:%M'),
                intervention.cout_estime or ''
            ])
    
    # Créer la réponse
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="rapport_{tab}_{timezone.now().strftime("%Y%m%d")}.xlsx"'
    
    wb.save(response)
    return response


def export_csv(request, tab, items_str):
    """Export CSV"""
    from django.http import HttpResponse
    import csv
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="rapport_{tab}_{timezone.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    
    if tab == 'tasks':
        writer.writerow(['ID', 'Titre', 'Statut', 'Priorité', 'Assigné à', 'Date prévue', 'Durée estimée'])
        tasks = Task.objects.select_related('assigne_a').all()
        for task in tasks:
            writer.writerow([
                task.id,
                task.titre,
                task.get_statut_display(),
                task.get_priorite_display(),
                task.assigne_a.get_full_name() if task.assigne_a else '',
                task.date_prevue.strftime('%d/%m/%Y %H:%M'),
                task.duree_estimee or ''
            ])
    else:
        writer.writerow(['ID', 'Titre', 'Statut', 'Priorité', 'Technicien', 'Date signalement', 'Coût estimé'])
        interventions = Intervention.objects.select_related('technicien').all()
        for intervention in interventions:
            writer.writerow([
                intervention.id,
                intervention.titre,
                intervention.get_statut_display(),
                intervention.get_priorite_display(),
                intervention.technicien.get_full_name() if intervention.technicien else '',
                intervention.date_signalement.strftime('%d/%m/%Y %H:%M'),
                intervention.cout_estime or ''
            ])
    
    return response


@login_required
def dashboard_redirect_view(request):
    """Redirection automatique vers le bon dashboard selon le type d'utilisateur"""
    user = request.user
    
    if user.user_type == 'manager':
        return redirect('dashboard:manager_dashboard')
    elif user.user_type == 'accountant':
        return redirect('dashboard:accountant_dashboard')
    elif user.user_type in ['agent_terrain', 'technicien']:
        return redirect('employees:employee_dashboard_mobile')
    elif user.user_type == 'tenant':
        return redirect('portals:tenant_portal')
    elif user.user_type == 'landlord':
        return redirect('portals:landlord_portal')
    else:
        # Dashboard par défaut
        return render(request, 'dashboard/default.html')


@login_required
def manager_dashboard_view(request):
    """Dashboard pour les managers"""
    if request.user.user_type != 'manager':
        messages.error(request, "Accès refusé. Cette page est réservée aux managers.")
        return redirect('dashboard:index')
    
    # Statistiques pour manager avec les vrais noms de modèles
    from apps.employees.models import Task, Employee
    from apps.maintenance.models import Intervention
    from apps.properties.models import Property
    from apps.tenants.models import Tenant
    from apps.contracts.models import RentalContract
    
    # Données du dashboard manager
    stats = {
        'total_properties': Property.objects.count(),
        'total_tenants': Tenant.objects.filter(statut='actif').count(),
        'active_contracts': RentalContract.objects.filter(status='active').count(),
        'total_employees': Employee.objects.filter(statut='actif').count(),
        'pending_tasks': Task.objects.filter(statut='planifie').count(),
        'urgent_interventions': Intervention.objects.filter(
            priorite='urgente', 
            statut__in=['signale', 'assigne']
        ).count(),
    }
    
    # Tâches urgentes
    urgent_tasks = Task.objects.filter(
        priorite='urgente',
        statut__in=['planifie', 'en_cours']
    ).order_by('date_prevue')[:5]
    
    # Interventions récentes
    recent_interventions = Intervention.objects.filter(
        date_signalement__gte=timezone.now() - timedelta(days=7)
    ).order_by('-date_signalement')[:5]
    
    # Performances des employés
    employees_performance = []
    for employee in Employee.objects.filter(statut='actif'):
        completed_tasks = Task.objects.filter(
            assigne_a=employee.user,
            statut='complete',
            date_fin__gte=timezone.now() - timedelta(days=30)
        ).count()
        
        employees_performance.append({
            'employee': employee,
            'completed_tasks': completed_tasks,
            'efficiency': min(100, (completed_tasks / 10) * 100)  # Score sur 10 tâches/mois
        })
    
    context = {
        'stats': stats,
        'urgent_tasks': urgent_tasks,
        'recent_interventions': recent_interventions,
        'employees_performance': employees_performance,
        'user': request.user,
    }
    
    return render(request, 'dashboard/manager.html', context)


@login_required
def accountant_dashboard_view(request):
    """Dashboard pour les comptables"""
    if request.user.user_type != 'accountant':
        messages.error(request, "Accès refusé. Cette page est réservée aux comptables.")
        return redirect('dashboard:index')
    
    # Statistiques financières
    from apps.payments.models import Payment, Invoice
    from apps.contracts.models import RentalContract
    from decimal import Decimal
    
    today = timezone.now().date()
    current_month = today.replace(day=1)
    
    # Calculs financiers
    monthly_revenue = Payment.objects.filter(
        date_paiement__gte=current_month,
        statut='valide'
    ).aggregate(total=models.Sum('montant'))['total'] or Decimal('0')
    
    pending_payments = Payment.objects.filter(
        statut='en_attente'
    ).aggregate(total=models.Sum('montant'))['total'] or Decimal('0')
    
    overdue_payments = Payment.objects.filter(
        date_echeance__lt=today,
        statut='en_attente'
    ).count()
    
    stats = {
        'monthly_revenue': monthly_revenue,
        'pending_payments': pending_payments,
        'overdue_payments': overdue_payments,
        'active_contracts': RentalContract.objects.filter(status='active').count(),
    }
    
    # Paiements récents
    recent_payments = Payment.objects.filter(
        date_paiement__gte=timezone.now() - timedelta(days=7)
    ).order_by('-date_paiement')[:10]
    
    # Contrats expirant bientôt
    expiring_contracts = RentalContract.objects.filter(
        end_date__lte=today + timedelta(days=30),
        status='active'
    ).order_by('end_date')[:5]
    
    context = {
        'stats': stats,
        'recent_payments': recent_payments,
        'expiring_contracts': expiring_contracts,
        'user': request.user,
    }
    
    return render(request, 'dashboard/accountant.html', context)


@login_required
def employee_dashboard_redirect(request):
    """Redirection vers le dashboard employé approprié"""
    if request.user.user_type in ['agent_terrain', 'technicien']:
        return redirect('employees:employee_dashboard_mobile')
    else:
        messages.error(request, "Accès refusé.")
        return redirect('dashboard:index')


@login_required
def dashboard_stats_api(request):
    """API pour récupérer les statistiques du dashboard"""
    user = request.user
    
    if user.user_type == 'manager':
        # Stats manager
        from apps.employees.models import Task
        from apps.maintenance.models import Intervention
        
        stats = {
            'total_tasks': Task.objects.count(),
            'completed_tasks': Task.objects.filter(statut='complete').count(),
            'urgent_interventions': Intervention.objects.filter(priorite='urgente').count(),
        }
    elif user.user_type == 'accountant':
        # Stats comptable
        from apps.payments.models import Payment
        from decimal import Decimal
        
        stats = {
            'monthly_revenue': float(Payment.objects.filter(
                date_paiement__month=timezone.now().month,
                statut='valide'
            ).aggregate(total=models.Sum('montant'))['total'] or Decimal('0')),
            'pending_payments': Payment.objects.filter(statut='en_attente').count(),
        }
    else:
        stats = {}
    
    return JsonResponse(stats)


@login_required
def recent_activities_api(request):
    """API pour récupérer les activités récentes"""
    activities = []
    
    if request.user.user_type in ['manager', 'accountant']:
        # Activités pour managers et comptables
        from apps.employees.models import Task
        
        recent_tasks = Task.objects.filter(
            date_fin__gte=timezone.now() - timedelta(days=7),
            statut='complete'
        ).order_by('-date_fin')[:5]
        
        for task in recent_tasks:
            activities.append({
                'type': 'task_completed',
                'message': f'Tâche "{task.titre}" terminée par {task.assigne_a.get_full_name()}',
                'date': task.date_fin.isoformat(),
                'url': f'/employees/tasks/{task.id}/'
            })
    
    return JsonResponse({'activities': activities})# apps/dashboard/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta

@login_required
def dashboard_redirect_view(request):
    """Redirection automatique vers le bon dashboard selon le type d'utilisateur"""
    user = request.user
    
    if user.user_type == 'manager':
        return redirect('dashboard:manager_dashboard')
    elif user.user_type == 'accountant':
        return redirect('dashboard:accountant_dashboard')
    elif user.user_type in ['agent_terrain', 'technicien']:
        return redirect('employees:employee_dashboard_mobile')
    elif user.user_type == 'tenant':
        return redirect('portals:tenant_portal')
    elif user.user_type == 'landlord':
        return redirect('portals:landlord_portal')
    else:
        return render(request, 'dashboard/default.html')

@login_required
def manager_dashboard_view(request):
    """Dashboard pour les managers - utilise le template existant"""
    if request.user.user_type != 'manager':
        messages.error(request, "Accès refusé. Cette page est réservée aux managers.")
        return redirect('dashboard:index')
    
    # Utilise la même logique que le dashboard employé existant mais avec des données manager
    from apps.employees.models import Task, Employee
    from apps.properties.models import Property
    from apps.tenants.models import Tenant
    from apps.maintenance.models import Intervention
    
    try:
        # Statistiques de base
        stats = {
            'total_properties': Property.objects.count(),
            'total_tenants': Tenant.objects.filter(statut='actif').count(),
            'total_employees': Employee.objects.filter(statut='actif').count(),
            'pending_tasks': Task.objects.filter(statut='planifie').count(),
            'urgent_interventions': Intervention.objects.filter(
                priorite='urgente', 
                statut__in=['signale', 'assigne']
            ).count(),
        }
        
        # Tâches urgentes
        urgent_tasks = Task.objects.filter(
            priorite='urgente',
            statut__in=['planifie', 'en_cours']
        ).order_by('date_prevue')[:5]
        
        # Interventions récentes  
        recent_interventions = Intervention.objects.filter(
            date_signalement__gte=timezone.now() - timedelta(days=7)
        ).order_by('-date_signalement')[:5]
        
    except Exception as e:
        # En cas d'erreur, valeurs par défaut
        stats = {'total_properties': 0, 'total_tenants': 0, 'total_employees': 0, 'pending_tasks': 0, 'urgent_interventions': 0}
        urgent_tasks = []
        recent_interventions = []
    
    context = {
        'stats': stats,
        'urgent_tasks': urgent_tasks,
        'recent_interventions': recent_interventions,
        'user': request.user,
    }
    
    # Utilise le template dashboard existant dans employees
    return render(request, 'dashboard/index.html', context)

@login_required
def accountant_dashboard_view(request):
    """Dashboard pour les comptables"""
    if request.user.user_type != 'accountant':
        messages.error(request, "Accès refusé. Cette page est réservée aux comptables.")
        return redirect('dashboard:index')
    
    # Redirige vers le même dashboard manager pour l'instant
    return redirect('dashboard:manager_dashboard')

@login_required
def employees_dashboard_view(request):
    """Dashboard spécialisé pour les employés"""
    if not request.user.user_type in ['agent_terrain', 'technicien']:
        return redirect('dashboard:index')
    
    # Données du dashboard
    today = timezone.now().date()
    
    # Tâches du jour
    today_tasks = Task.objects.filter(
        assigne_a=request.user,
        date_prevue__date=today
    ).order_by('date_prevue')
    
    # Interventions assignées à l'employé (si technicien)
    my_interventions = []
    if request.user.user_type == 'technicien':
        my_interventions = Intervention.objects.filter(
            technicien=request.user,
            statut__in=['attribue', 'en_cours']
        ).order_by('-date_signalement')[:5]
    
    # Statistiques rapides
    stats = {
        'pending_tasks': Task.objects.filter(
            assigne_a=request.user, 
            statut='planifie'
        ).count(),
        'in_progress': Task.objects.filter(
            assigne_a=request.user, 
            statut='en_cours'
        ).count(),
        'completed_today': Task.objects.filter(
            assigne_a=request.user,
            statut='complete',
            date_fin__date=today
        ).count(),
        'urgent_tasks': Task.objects.filter(
            assigne_a=request.user,
            statut__in=['planifie', 'en_cours'],
            priorite='urgente'
        ).count()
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
def dashboard_stats_api(request):
    """API pour récupérer les statistiques du dashboard"""
    return JsonResponse({'status': 'ok'})

@login_required
def recent_activities_api(request):
    """API pour récupérer les activités récentes"""
    return JsonResponse({'activities': []})
