from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.urls import reverse
from django.http import HttpResponseRedirect
from .models import RentalContract


@admin.register(RentalContract)
class RentalContractAdmin(admin.ModelAdmin):
    list_display = (
        'contract_number', 'property', 'tenant', 'start_date', 
        'end_date', 'monthly_rent', 'status', 'duration_display'
    )
    list_filter = (
        'status', 'start_date', 'end_date', 
        'property__property_type', 'property__city'  # CORRIGÉ
    )
    search_fields = (
        'contract_number', 
        'property__name', 'property__reference',  # CORRIGÉ
        'tenant__user__username', 'tenant__user__first_name', 'tenant__user__last_name'
    )
    readonly_fields = (
        'contract_number', 'created_at', 'updated_at', 
        'duration_display', 'days_remaining'
    )
    date_hierarchy = 'start_date'
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('contract_number', 'property', 'tenant')
        }),
        ('Période du contrat', {
            'fields': ('start_date', 'end_date', 'duration_display', 'days_remaining')
        }),
        ('Conditions financières', {
            'fields': ('monthly_rent',)
        }),
        ('Statut', {
            'fields': ('status',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    # Actions personnalisées
    actions = ['activate_contracts', 'terminate_contracts', 'renew_contracts']
    
    def duration_display(self, obj):
        """Affiche la durée du contrat en mois"""
        if obj.start_date and obj.end_date:
            duration = (obj.end_date - obj.start_date).days
            months = duration // 30
            return f"{months} mois ({duration} jours)"
        return "-"
    duration_display.short_description = 'Durée du contrat'
    
    def days_remaining(self, obj):
        """Affiche les jours restants jusqu'à la fin du contrat"""
        if obj.end_date:
            today = timezone.now().date()
            remaining = (obj.end_date - today).days
            
            if remaining > 0:
                if remaining <= 30:
                    return format_html(
                        '<span style="color: orange; font-weight: bold;">{} jours restants</span>', 
                        remaining
                    )
                else:
                    return format_html('{} jours restants', remaining)
            elif remaining == 0:
                return format_html('<span style="color: red; font-weight: bold;">Expire aujourd\'hui</span>')
            else:
                return format_html(
                    '<span style="color: red; font-weight: bold;">Expiré depuis {} jours</span>', 
                    abs(remaining)
                )
        return "-"
    days_remaining.short_description = 'Jours restants'
    
    def activate_contracts(self, request, queryset):
        """Action pour activer les contrats"""
        updated = queryset.filter(status='draft').update(status='active')
        self.message_user(request, f"{updated} contrat(s) activé(s).")
    activate_contracts.short_description = "Activer les contrats sélectionnés"
    
    def terminate_contracts(self, request, queryset):
        """Action pour résilier les contrats"""
        updated = queryset.filter(status='active').update(status='terminated')
        self.message_user(request, f"{updated} contrat(s) résilié(s).")
    terminate_contracts.short_description = "Résilier les contrats sélectionnés"
    
    def renew_contracts(self, request, queryset):
        """Action pour renouveler les contrats"""
        updated = queryset.filter(status='active').update(status='renewed')
        self.message_user(request, f"{updated} contrat(s) renouvelé(s).")
    renew_contracts.short_description = "Renouveler les contrats sélectionnés"
    
    # Personnalisation de l'affichage
    def get_queryset(self, request):
        """Optimise les requêtes avec select_related"""
        return super().get_queryset(request).select_related(
            'property', 'tenant', 'tenant__user'
        )
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Personnalise les champs de clé étrangère"""
        if db_field.name == "property":
            # Ne montrer que les propriétés libres ou en maintenance - CORRIGÉ
            kwargs["queryset"] = db_field.related_model.objects.filter(
                occupancy_status__in=['available', 'maintenance']
            )
        elif db_field.name == "tenant":
            # Optimiser la requête pour les locataires
            kwargs["queryset"] = db_field.related_model.objects.select_related('user')
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    # Méthodes d'affichage personnalisées
    def property(self, obj):
        """Affichage personnalisé de la propriété"""
        if obj.property:
            return format_html(
                '<a href="{}">{} - {}</a>',
                reverse('admin:properties_property_change', args=[obj.property.pk]),
                obj.property.reference if hasattr(obj.property, 'reference') else obj.property.pk,
                obj.property.name  # CORRIGÉ
            )
        return "-"
    property.short_description = 'Propriété'
    
    def tenant(self, obj):
        """Affichage personnalisé du locataire"""
        if obj.tenant and obj.tenant.user:
            full_name = obj.tenant.user.get_full_name() or obj.tenant.user.username
            return format_html(
                '<a href="{}">{}</a>',
                reverse('admin:tenants_tenant_change', args=[obj.tenant.pk]),
                full_name
            )
        return "-"
    tenant.short_description = 'Locataire'
    
    # Configuration des colonnes
    def get_list_display(self, request):
        """Personnalise l'affichage selon les permissions"""
        list_display = list(self.list_display)
        
        # Ajouter des colonnes selon le rôle de l'utilisateur
        if request.user.is_superuser:
            if 'created_at' not in list_display:
                list_display.append('created_at')
        
        return list_display
    
    # Personnalisation des filtres
    def get_list_filter(self, request):
        """Personnalise les filtres selon l'utilisateur"""
        filters = list(self.list_filter)
        
        # Ajouter des filtres pour les super utilisateurs
        if request.user.is_superuser:
            if 'created_at' not in filters:
                filters.append('created_at')
        
        return filters
    
    # Actions sur les changements d'objet
    def save_model(self, request, obj, form, change):
        """Actions lors de la sauvegarde"""
        # Définir l'utilisateur qui a créé/modifié
        if not change:  # Nouvel objet
            # Vous pouvez ajouter des champs pour tracker qui a créé
            pass
        
        super().save_model(request, obj, form, change)
        
        # Actions post-sauvegarde - CORRIGÉ
        if change and 'status' in form.changed_data:
            # Logique quand le statut change
            if obj.status == 'active':
                # Marquer la propriété comme occupée
                if hasattr(obj.property, 'occupancy_status'):
                    obj.property.occupancy_status = 'occupied'
                    obj.property.save()
            elif obj.status == 'terminated':
                # Marquer la propriété comme libre
                if hasattr(obj.property, 'occupancy_status'):
                    obj.property.occupancy_status = 'available'
                    obj.property.save()
    
    # Configuration des permissions
    def has_delete_permission(self, request, obj=None):
        """Personnalise les permissions de suppression"""
        if obj and obj.status == 'active':
            # Ne pas permettre la suppression des contrats actifs
            return False
        return super().has_delete_permission(request, obj)
    
    # Messages d'aide
    class Media:
        css = {
            'all': ('admin/css/contracts.css',)  # CSS personnalisé si nécessaire
        }


# Configuration globale de l'admin pour cette app
admin.site.site_header = "Seyni Properties - Administration"
admin.site.site_title = "Seyni Properties"
admin.site.index_title = "Gestion des Contrats"