from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal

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
        
        # Statistiques financières
        context.update({
            'monthly_revenue': Payment.objects.filter(
                statut='valide',
                date_paiement__range=[start_of_month, today]
            ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00'),
            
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