from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Sum
from django.utils import timezone
from .models import Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = (
        'user_display', 'piece_identite', 'date_entree', 'situation_professionnelle',
        'revenus_mensuels', 'statut', 'contracts_count', 'total_paid'
    )
    list_filter = (
        'statut', 'date_entree', 'nombre_personnes', 
        'situation_professionnelle', 'created_at'
    )
    search_fields = (
        'user__username', 'user__first_name', 'user__last_name',
        'user__email', 'piece_identite', 'garant_nom'
    )
    readonly_fields = (
        'created_at', 'updated_at', 'contracts_count', 
        'total_paid', 'pending_payments_status', 'interventions_count'
    )
    date_hierarchy = 'date_entree'
    
    fieldsets = (
        ('Utilisateur', {
            'fields': ('user',)
        }),
        ('Informations personnelles', {
            'fields': (
                'date_entree', 'piece_identite', 'situation_professionnelle',
                'revenus_mensuels', 'nombre_personnes'
            )
        }),
        ('Informations garant', {
            'fields': ('garant_nom', 'garant_telephone', 'garant_adresse'),
            'classes': ('collapse',)
        }),
        ('Statut et notes', {
            'fields': ('statut', 'notes')
        }),
        ('Statistiques', {
            'fields': (
                'contracts_count', 'total_paid', 
                'pending_payments_status', 'interventions_count'
            ),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    # Actions personnalisées
    actions = ['activate_tenants', 'suspend_tenants', 'export_tenants_data']
    
    def user_display(self, obj):
        """Affichage personnalisé de l'utilisateur"""
        if obj.user:
            full_name = obj.user.get_full_name() or obj.user.username
            return format_html(
                '<a href="{}" title="Voir le profil utilisateur">{}</a><br>'
                '<small style="color: #666;">{}</small>',
                reverse('admin:accounts_customuser_change', args=[obj.user.pk]),
                full_name,
                obj.user.email or obj.user.username
            )
        return "-"
    user_display.short_description = 'Utilisateur'
    user_display.admin_order_field = 'user__last_name'
    
    def contracts_count(self, obj):
        """Affiche le nombre de contrats"""
        count = obj.contracts.count() if hasattr(obj, 'contracts') else 0
        active_count = obj.active_contracts.count() if hasattr(obj, 'active_contracts') else 0
        
        if count > 0:
            return format_html(
                '<span title="Total: {} | Actifs: {}">{} contrat(s)</span><br>'
                '<small style="color: green;">{} actif(s)</small>',
                count, active_count, count, active_count
            )
        return format_html('<span style="color: #ccc;">Aucun contrat</span>')
    contracts_count.short_description = 'Contrats'
    
    def total_paid(self, obj):
        """Affiche le montant total payé"""
        try:
            total = obj.get_total_paid_amount()
            if total > 0:
                return format_html(
                    '<span style="color: green; font-weight: bold;">{:,.0f} FCFA</span>',
                    total
                )
            else:
                return format_html('<span style="color: #ccc;">0 FCFA</span>')
        except:
            return "-"
    total_paid.short_description = 'Total payé'
    
    def pending_payments_status(self, obj):
        """Affiche le statut des paiements en attente"""
        try:
            has_pending = obj.has_pending_payments()
            if has_pending:
                return format_html(
                    '<span style="color: red; font-weight: bold;">⚠️ Paiements en attente</span>'
                )
            else:
                return format_html(
                    '<span style="color: green;">✅ À jour</span>'
                )
        except:
            return "-"
    pending_payments_status.short_description = 'Statut paiements'
    
    def interventions_count(self, obj):
        """Affiche le nombre d'interventions"""
        try:
            count = obj.get_interventions().count()
            if count > 0:
                recent_count = obj.get_interventions().filter(
                    date_signalement__gte=timezone.now() - timezone.timedelta(days=30)
                ).count()
                
                return format_html(
                    '<span title="Total: {} | Ce mois: {}">{} intervention(s)</span><br>'
                    '<small style="color: orange;">{} ce mois</small>',
                    count, recent_count, count, recent_count
                )
            else:
                return format_html('<span style="color: #ccc;">Aucune</span>')
        except:
            return "-"
    interventions_count.short_description = 'Interventions'
    
    # Actions personnalisées
    def activate_tenants(self, request, queryset):
        """Action pour activer les locataires"""
        updated = queryset.update(statut='actif')
        self.message_user(request, f"{updated} locataire(s) activé(s).")
    activate_tenants.short_description = "Activer les locataires sélectionnés"
    
    def suspend_tenants(self, request, queryset):
        """Action pour suspendre les locataires"""
        updated = queryset.update(statut='suspendu')
        self.message_user(request, f"{updated} locataire(s) suspendu(s).")
    suspend_tenants.short_description = "Suspendre les locataires sélectionnés"
    
    def export_tenants_data(self, request, queryset):
        """Action pour exporter les données des locataires"""
        # Ici vous pouvez implémenter l'export CSV/Excel
        self.message_user(
            request, 
            f"Export de {queryset.count()} locataire(s) préparé. "
            "Fonctionnalité à implémenter."
        )
    export_tenants_data.short_description = "Exporter les données sélectionnées"
    
    # Optimisation des requêtes
    def get_queryset(self, request):
        """Optimise les requêtes avec select_related et prefetch_related"""
        return super().get_queryset(request).select_related(
            'user'
        ).prefetch_related(
            'contracts'
        ).annotate(
            contracts_count=Count('contracts')
        )
    
    # Personnalisation des formulaires
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Personnalise les champs de clé étrangère"""
        if db_field.name == "user":
            # Ne montrer que les utilisateurs de type 'tenant'
            kwargs["queryset"] = db_field.related_model.objects.filter(
                user_type='tenant'
            )
            # Améliorer l'affichage dans le select
            kwargs["empty_label"] = "Sélectionner un utilisateur locataire"
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    # Méthodes d'aide pour l'affichage
    def get_list_display(self, request):
        """Personnalise l'affichage selon les permissions"""
        list_display = list(self.list_display)
        
        # Ajouter des colonnes pour les super utilisateurs
        if request.user.is_superuser:
            if 'created_at' not in list_display:
                list_display.append('created_at')
        
        return list_display
    
    # Actions sur les objets
    def save_model(self, request, obj, form, change):
        """Actions lors de la sauvegarde"""
        super().save_model(request, obj, form, change)
        
        # Actions post-sauvegarde selon le statut
        if 'statut' in form.changed_data:
            if obj.statut == 'suspendu':
                # Logique de suspension (notifications, etc.)
                pass
            elif obj.statut == 'actif':
                # Logique d'activation
                pass
    
    # Permissions personnalisées
    def has_delete_permission(self, request, obj=None):
        """Personnalise les permissions de suppression"""
        if obj:
            # Ne pas permettre la suppression si le locataire a des contrats actifs
            try:
                if obj.active_contracts.exists():
                    return False
            except:
                pass
        
        return super().has_delete_permission(request, obj)
    
    # Interface améliorée
    def get_readonly_fields(self, request, obj=None):
        """Champs en lecture seule selon le contexte"""
        readonly_fields = list(self.readonly_fields)
        
        # Si l'objet existe et a des contrats actifs, 
        # empêcher la modification de certains champs critiques
        if obj and hasattr(obj, 'active_contracts'):
            try:
                if obj.active_contracts.exists():
                    readonly_fields.extend(['user', 'piece_identite'])
            except:
                pass
        
        return readonly_fields
    
    # CSS et JS personnalisés
    class Media:
        css = {
            'all': ('admin/css/tenants.css',)
        }
        js = ('admin/js/tenants.js',)


# Inline pour afficher les locataires dans d'autres modèles si nécessaire
class TenantInline(admin.TabularInline):
    model = Tenant
    extra = 0
    readonly_fields = ('created_at', 'total_paid')
    fields = (
        'piece_identite', 'date_entree', 'situation_professionnelle', 
        'statut', 'created_at'
    )
    
    def total_paid(self, obj):
        """Version simplifiée pour l'inline"""
        try:
            return f"{obj.get_total_paid_amount():,.0f} FCFA"
        except:
            return "0 FCFA"
    total_paid.short_description = 'Total payé'