from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, Http404, JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.urls import reverse
from django.utils import timezone
from datetime import datetime, timedelta
import logging

from .models import RentalContract
from .forms import RentalContractForm

logger = logging.getLogger(__name__)


@login_required
def contract_list_view(request):
    """
    Vue liste des contrats avec filtres, pagination et statistiques réelles
    """
    # Récupérer tous les contrats avec les relations
    contracts = RentalContract.objects.select_related(
        'property', 'tenant__user'
    ).order_by('-created_at')
    
    # Filtres
    search = request.GET.get('search', '')
    statut = request.GET.get('statut', '')
    
    if search:
        contracts = contracts.filter(
            Q(contract_number__icontains=search) |
            Q(property__name__icontains=search) |
            Q(tenant__user__first_name__icontains=search) |
            Q(tenant__user__last_name__icontains=search)
        )
    
    if statut:
        contracts = contracts.filter(status=statut)
    
    # Permissions selon le type d'utilisateur
    if not request.user.is_staff:
        if hasattr(request.user, 'tenant'):
            contracts = contracts.filter(tenant__user=request.user)
        elif hasattr(request.user, 'landlord'):
            contracts = contracts.filter(property__landlord__user=request.user)
        else:
            contracts = contracts.none()
    
    # Calcul des statistiques RÉELLES
    all_contracts = RentalContract.objects.all()
    
    # Date actuelle pour les calculs
    today = timezone.now().date()
    
    # Statistiques principales
    stats = {
        'active_contracts': all_contracts.filter(status='active').count(),
        'draft_contracts': all_contracts.filter(status='draft').count(),
        'expired_contracts': all_contracts.filter(status='expired').count(),
        'terminated_contracts': all_contracts.filter(status='terminated').count(),
        'total_contracts': all_contracts.count(),
    }
    
    # Contrats qui expirent bientôt (dans les 30 prochains jours)
    expiring_date = today + timedelta(days=30)
    stats['expiring_soon'] = all_contracts.filter(
        status='active',
        end_date__lte=expiring_date,
        end_date__gte=today
    ).count()
    
    # Revenus mensuels (somme des loyers des contrats actifs)
    monthly_revenue = all_contracts.filter(
        status='active'
    ).aggregate(
        total=Sum('monthly_rent')
    )['total'] or 0
    
    stats['monthly_revenue'] = monthly_revenue
    
    # Statistiques supplémentaires
    stats['contracts_this_month'] = all_contracts.filter(
        created_at__month=today.month,
        created_at__year=today.year
    ).count()
    
    # Pagination
    paginator = Paginator(contracts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'contracts': page_obj,
        'search': search,
        'statut': statut,
        'statut_choices': [
            ('draft', 'Brouillon'), 
            ('active', 'Actif'), 
            ('expired', 'Expiré'), 
            ('terminated', 'Résilié')
        ],
        'stats': stats,
    }
    
    return render(request, 'contracts/list.html', context)


@login_required
def contract_detail_view(request, pk):
    """
    Vue détail d'un contrat
    """
    contract = get_object_or_404(RentalContract, pk=pk)
    
    # Vérification des permissions
    can_edit = False
    if request.user.is_staff:
        can_edit = True
    elif hasattr(request.user, 'tenant') and contract.tenant.user == request.user:
        can_edit = False  # Les locataires ne peuvent que consulter
    elif hasattr(request.user, 'landlord') and hasattr(contract.property, 'landlord') and contract.property.landlord.user == request.user:
        can_edit = False  # Les bailleurs ne peuvent que consulter
    else:
        raise Http404("Contrat non trouvé")
    
    context = {
        'contract': contract,
        'can_edit': can_edit,
    }
    
    return render(request, 'contracts/detail.html', context)


@login_required
def contract_create_view(request):
    """
    Vue création d'un contrat
    """
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas l'autorisation de créer des contrats.")
        return redirect('contracts:list')
    
    if request.method == 'POST':
        form = RentalContractForm(request.POST, request.FILES)
        if form.is_valid():
            contract = form.save()
            messages.success(request, f"Contrat {contract.contract_number} créé avec succès.")
            return redirect('contracts:detail', pk=contract.pk)
        else:
            messages.error(request, "Erreur dans le formulaire. Veuillez corriger les champs en rouge.")
    else:
        form = RentalContractForm()
    
    context = {
        'form': form,
        'title': 'Nouveau contrat'
    }
    
    return render(request, 'contracts/form.html', context)


@login_required
def contract_edit_view(request, pk):
    """
    Vue modification d'un contrat
    """
    contract = get_object_or_404(RentalContract, pk=pk)
    
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas l'autorisation de modifier des contrats.")
        return redirect('contracts:detail', pk=pk)
    
    if request.method == 'POST':
        form = RentalContractForm(request.POST, request.FILES, instance=contract)
        if form.is_valid():
            contract = form.save()
            messages.success(request, f"Contrat {contract.contract_number} modifié avec succès.")
            return redirect('contracts:detail', pk=contract.pk)
        else:
            messages.error(request, "Erreur dans le formulaire. Veuillez corriger les champs en rouge.")
    else:
        form = RentalContractForm(instance=contract)
    
    context = {
        'form': form,
        'contract': contract,
        'title': f'Modifier le contrat {contract.contract_number}'
    }
    
    return render(request, 'contracts/form.html', context)


@login_required
def contract_delete_view(request, pk):
    """
    Vue suppression d'un contrat
    """
    contract = get_object_or_404(RentalContract, pk=pk)
    
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas l'autorisation de supprimer des contrats.")
        return redirect('contracts:detail', pk=pk)
    
    if request.method == 'POST':
        contract_number = contract.contract_number
        contract.delete()
        messages.success(request, f"Contrat {contract_number} supprimé avec succès.")
        return redirect('contracts:list')
    
    context = {
        'contract': contract,
    }
    
    return render(request, 'contracts/confirm_delete.html', context)


# ============ VUES PDF (TEMPORAIREMENT DÉSACTIVÉES) ============

def contract_download_pdf(request, pk):
    """
    Télécharge le contrat en format PDF - VERSION TEMPORAIRE
    """
    contract = get_object_or_404(RentalContract, pk=pk)
    messages.info(request, "Génération PDF en cours de développement.")
    return redirect('contracts:detail', pk=pk)


def contract_print_view(request, pk):
    """
    Affiche le contrat dans une vue imprimable (HTML) - VERSION TEMPORAIRE
    """
    contract = get_object_or_404(RentalContract, pk=pk)
    context = {
        'contract': contract,
        'print_mode': True,
    }
    return render(request, 'contracts/detail.html', context)


# ============ API ENDPOINTS ============

@login_required
@require_http_methods(["GET"])
def contract_api_list(request):
    """
    API endpoint pour la liste des contrats (pour AJAX)
    """
    contracts = RentalContract.objects.select_related(
        'property', 'tenant__user'
    ).order_by('-created_at')
    
    # Filtres similaires à la vue liste
    search = request.GET.get('search', '')
    statut = request.GET.get('statut', '')
    
    if search:
        contracts = contracts.filter(
            Q(contract_number__icontains=search) |
            Q(property__name__icontains=search) |
            Q(tenant__user__first_name__icontains=search) |
            Q(tenant__user__last_name__icontains=search)
        )
    
    if statut:
        contracts = contracts.filter(status=statut)
    
    # Permissions
    if not request.user.is_staff:
        if hasattr(request.user, 'tenant'):
            contracts = contracts.filter(tenant__user=request.user)
        elif hasattr(request.user, 'landlord'):
            contracts = contracts.filter(property__landlord__user=request.user)
        else:
            contracts = contracts.none()
    
    # Limitation pour l'API
    contracts = contracts[:50]
    
    data = []
    for contract in contracts:
        data.append({
            'id': contract.id,
            'contract_number': contract.contract_number,
            'property_name': contract.property.name if hasattr(contract.property, 'name') else str(contract.property),
            'tenant_name': contract.tenant.user.get_full_name(),
            'start_date': contract.start_date.strftime('%d/%m/%Y'),
            'end_date': contract.end_date.strftime('%d/%m/%Y'),
            'monthly_rent': float(contract.monthly_rent),
            'status': contract.get_status_display() if hasattr(contract, 'get_status_display') else contract.status.title(),
            'status_code': contract.status,
        })
    
    return JsonResponse({
        'contracts': data,
        'count': len(data)
    })


@login_required
@require_http_methods(["GET"])
def contract_stats_api(request):
    """
    API endpoint pour les statistiques en temps réel
    """
    try:
        today = timezone.now().date()
        expiring_date = today + timedelta(days=30)
        
        all_contracts = RentalContract.objects.all()
        
        stats = {
            'active_contracts': all_contracts.filter(status='active').count(),
            'draft_contracts': all_contracts.filter(status='draft').count(),
            'expired_contracts': all_contracts.filter(status='expired').count(),
            'terminated_contracts': all_contracts.filter(status='terminated').count(),
            'total_contracts': all_contracts.count(),
            'expiring_soon': all_contracts.filter(
                status='active',
                end_date__lte=expiring_date,
                end_date__gte=today
            ).count(),
            'monthly_revenue': float(all_contracts.filter(
                status='active'
            ).aggregate(total=Sum('monthly_rent'))['total'] or 0),
            'contracts_this_month': all_contracts.filter(
                created_at__month=today.month,
                created_at__year=today.year
            ).count(),
        }
        
        return JsonResponse({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Erreur lors du calcul des statistiques: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Erreur lors du calcul des statistiques'
        }, status=500)


@login_required
@require_http_methods(["GET"])
def contract_pdf_info(request, pk):
    """
    API endpoint pour obtenir les informations du contrat avant génération PDF
    """
    try:
        contract = get_object_or_404(RentalContract, pk=pk)
        
        # Vérification des permissions
        if not request.user.is_staff and hasattr(request.user, 'tenant'):
            if contract.tenant.user != request.user:
                return JsonResponse({'error': 'Non autorisé'}, status=403)
        elif not request.user.is_staff and hasattr(request.user, 'landlord'):
            if hasattr(contract.property, 'landlord') and contract.property.landlord.user != request.user:
                return JsonResponse({'error': 'Non autorisé'}, status=403)
        elif not request.user.is_staff:
            return JsonResponse({'error': 'Non autorisé'}, status=403)
        
        data = {
            'contract_number': contract.contract_number,
            'tenant_name': contract.tenant.user.get_full_name(),
            'property_name': contract.property.name if hasattr(contract.property, 'name') else str(contract.property),
            'start_date': contract.start_date.strftime('%d/%m/%Y'),
            'end_date': contract.end_date.strftime('%d/%m/%Y'),
            'monthly_rent': float(contract.monthly_rent),
            'status': contract.get_status_display() if hasattr(contract, 'get_status_display') else contract.status.title(),
        }
        
        return JsonResponse(data)
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des données du contrat {pk}: {str(e)}")
        return JsonResponse({'error': 'Erreur lors de la récupération des données'}, status=500)