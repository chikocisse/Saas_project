from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import (
    Intervention, InterventionMedia, MaintenanceSchedule,
    InterventionChecklistItem, InterventionTemplate, InterventionTemplateChecklistItem
)


@admin.register(Intervention)
class InterventionAdmin(admin.ModelAdmin):
    list_display = (
        'numero_intervention', 'property_display', 'type_intervention', 
        'priorite', 'statut', 'date_signalement'
    )
    list_filter = ('type_intervention', 'priorite', 'statut', 'date_signalement')
    search_fields = (
        'numero_intervention', 'bien__name', 'titre'  # CORRIGÉ: bien__name
    )
    readonly_fields = ('numero_intervention', 'created_at', 'updated_at', 'date_signalement')
    date_hierarchy = 'date_signalement'
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('numero_intervention', 'bien', 'locataire', 'technicien')
        }),
        ('Détails intervention', {
            'fields': ('type_intervention', 'priorite', 'titre', 'description')
        }),
        ('Dates', {
            'fields': ('date_signalement', 'date_assignation', 'date_debut', 'date_fin')
        }),
        ('Coûts', {
            'fields': ('cout_estime', 'cout_reel'),
            'classes': ('collapse',)
        }),
        ('Statut et commentaires', {
            'fields': ('statut', 'commentaire_technicien', 'satisfaction_locataire')
        }),
        ('Métadonnées', {
            'fields': ('signale_par', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['assign_to_technician', 'mark_as_completed', 'mark_as_cancelled']
    
    def property_display(self, obj):
        """Affichage personnalisé de la propriété"""
        if obj.bien:
            return format_html(
                '<a href="{}" title="Voir la propriété">{}</a><br>'
                '<small style="color: #666;">{}</small>',
                reverse('admin:properties_property_change', args=[obj.bien.pk]),
                obj.bien.reference,
                obj.bien.name
            )
        return "-"
    property_display.short_description = 'Propriété'
    property_display.admin_order_field = 'bien__reference'
    
    def assign_to_technician(self, request, queryset):
        """Action pour assigner à un technicien"""
        self.message_user(
            request, 
            f"Assignation de {queryset.count()} intervention(s) - "
            "Fonctionnalité à implémenter complètement."
        )
    assign_to_technician.short_description = "Assigner à un technicien"
    
    def mark_as_completed(self, request, queryset):
        """Action pour marquer comme terminé"""
        updated = queryset.filter(statut__in=['signale', 'assigne', 'en_cours']).update(
            statut='complete'
        )
        self.message_user(request, f"{updated} intervention(s) marquée(s) comme terminée(s).")
    mark_as_completed.short_description = "Marquer comme terminées"
    
    def mark_as_cancelled(self, request, queryset):
        """Action pour annuler"""
        updated = queryset.filter(statut__in=['signale', 'assigne']).update(
            statut='annule'
        )
        self.message_user(request, f"{updated} intervention(s) annulée(s).")
    mark_as_cancelled.short_description = "Annuler les interventions"
    
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related(
            'bien', 'locataire', 'locataire__user', 'technicien'
        )


@admin.register(InterventionMedia)
class InterventionMediaAdmin(admin.ModelAdmin):
    list_display = (
        'intervention', 'type_media', 'description', 'created_at'  # CORRIGÉ: created_at
    )
    list_filter = ('type_media', 'created_at')  # CORRIGÉ: created_at
    search_fields = ('intervention__numero_intervention', 'description')
    readonly_fields = ('created_at', 'updated_at')  # CORRIGÉ: utiliser BaseModel fields
    
    fieldsets = (
        ('Intervention', {
            'fields': ('intervention', 'type_media', 'uploaded_by')
        }),
        ('Fichier', {
            'fields': ('fichier', 'description')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related('intervention', 'uploaded_by')


@admin.register(MaintenanceSchedule)
class MaintenanceScheduleAdmin(admin.ModelAdmin):
    list_display = (
        'titre', 'bien', 'type_maintenance', 'frequence', 
        'prochaine_maintenance', 'is_active'
    )
    list_filter = ('type_maintenance', 'frequence', 'is_active', 'prochaine_maintenance')
    search_fields = ('titre', 'bien__name', 'description')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'prochaine_maintenance'
    
    actions = ['generate_interventions', 'activate_schedules', 'deactivate_schedules']
    
    def generate_interventions(self, request, queryset):
        """Action pour générer les interventions"""
        count = 0
        for schedule in queryset.filter(is_active=True):
            intervention = schedule.generate_next_intervention()
            if intervention:
                count += 1
        
        self.message_user(request, f"{count} intervention(s) générée(s).")
    generate_interventions.short_description = "Générer les interventions"
    
    def activate_schedules(self, request, queryset):
        """Action pour activer les programmations"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} programmation(s) activée(s).")
    activate_schedules.short_description = "Activer les programmations"
    
    def deactivate_schedules(self, request, queryset):
        """Action pour désactiver les programmations"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} programmation(s) désactivée(s).")
    deactivate_schedules.short_description = "Désactiver les programmations"


@admin.register(InterventionTemplate)
class InterventionTemplateAdmin(admin.ModelAdmin):
    list_display = (
        'nom', 'type_intervention', 'duree_estimee', 
        'cout_estime', 'is_active'
    )
    list_filter = ('type_intervention', 'is_active')
    search_fields = ('nom', 'description')
    readonly_fields = ('created_at', 'updated_at')
    
    actions = ['activate_templates', 'deactivate_templates']
    
    def activate_templates(self, request, queryset):
        """Action pour activer les templates"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} template(s) activé(s).")
    activate_templates.short_description = "Activer les templates"
    
    def deactivate_templates(self, request, queryset):
        """Action pour désactiver les templates"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} template(s) désactivé(s).")
    deactivate_templates.short_description = "Désactiver les templates"


# Enregistrement simple pour les autres modèles
admin.site.register(InterventionChecklistItem)
admin.site.register(InterventionTemplateChecklistItem)