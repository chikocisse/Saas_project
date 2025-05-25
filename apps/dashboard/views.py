# apps/dashboard/views.py

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.contrib.auth import get_user_model
from django.db import transaction  # AJOUTER CETTE LIGNE
from datetime import datetime, timedelta
from decimal import Decimal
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