from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count
from .models import Property, PropertyMedia


class PropertyMediaInline(admin.TabularInline):
    """Inline pour afficher les médias dans les propriétés"""
    model = PropertyMedia
    extra = 1
    readonly_fields = ('date_uploaded',)
    fields = (
        'media_type', 'file', 'title', 'is_main', 'order'
    )


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'name', 'property_type', 'city', 
        'occupancy_status', 'base_rent', 'landlord_display', 'media_count'
    )
    list_filter = (
        'property_type', 'occupancy_status', 'rental_mode', 
        'is_furnished', 'city', 'neighborhood'
    )
    search_fields = (
        'reference', 'name', 'address', 'city', 'neighborhood',
        'landlord__user__username', 'landlord__user__first_name'
    )
    readonly_fields = (
        'reference', 'date_created', 'date_updated', 
        'total_rent', 'current_contract_display', 'media_count'
    )
    date_hierarchy = 'date_created'
    inlines = [PropertyMediaInline]
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('reference', 'name', 'property_type', 'landlord')
        }),
        ('Localisation', {
            'fields': ('address', 'neighborhood', 'city', 'postal_code')
        }),
        ('Caractéristiques', {
            'fields': (
                'surface_area', 'rooms_count', 'bedrooms_count', 
                'bathrooms_count', 'is_furnished'
            )
        }),
        ('Statut et mode', {
            'fields': ('occupancy_status', 'rental_mode')
        }),
        ('Tarification', {
            'fields': ('base_rent', 'charges', 'security_deposit', 'total_rent')
        }),
        ('Détails', {
            'fields': ('description', 'amenities'),
            'classes': ('collapse',)
        }),
        ('État actuel', {
            'fields': ('current_contract_display', 'media_count'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('date_created', 'date_updated'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_available', 'mark_as_maintenance', 'mark_as_occupied']
    
    def landlord_display(self, obj):
        """Affichage personnalisé du bailleur"""
        if obj.landlord and obj.landlord.user:
            name = obj.landlord.user.get_full_name() or obj.landlord.user.username
            return format_html(
                '<a href="{}" title="Voir le bailleur">{}</a>',
                reverse('admin:landlords_landlord_change', args=[obj.landlord.pk]),
                name
            )
        return "-"
    landlord_display.short_description = 'Bailleur'
    landlord_display.admin_order_field = 'landlord__user__last_name'
    
    def total_rent(self, obj):
        """Affiche le loyer total"""
        total = obj.total_rent
        return format_html(
            '<strong>{:,.0f} FCFA</strong><br>'
            '<small>Base: {:,.0f} + Charges: {:,.0f}</small>',
            total, obj.base_rent, obj.charges
        )
    total_rent.short_description = 'Loyer total'
    
    def current_contract_display(self, obj):
        """Affiche le contrat actuel"""
        try:
            contract = obj.current_contract
            if contract:
                tenant_name = contract.tenant.user.get_full_name() if hasattr(contract, 'tenant') else "N/A"
                return format_html(
                    '<span style="color: green;">✅ Loué</span><br>'
                    '<small>Locataire: {}</small>',
                    tenant_name
                )
            else:
                if obj.occupancy_status == 'available':
                    return format_html('<span style="color: blue;">🏠 Libre</span>')
                elif obj.occupancy_status == 'maintenance':
                    return format_html('<span style="color: orange;">🔧 En maintenance</span>')
                else:
                    return format_html('<span style="color: red;">❓ Statut inconnu</span>')
        except:
            return "-"
    current_contract_display.short_description = 'Contrat actuel'
    
    def media_count(self, obj):
        """Compte les médias associés"""
        try:
            count = obj.media.count()
            photos_count = obj.media.filter(media_type='photo').count()
            
            if count > 0:
                return format_html(
                    '<span title="Total: {} | Photos: {}">{} média(s)</span><br>'
                    '<small style="color: green;">{} photo(s)</small>',
                    count, photos_count, count, photos_count
                )
            else:
                return format_html('<span style="color: #ccc;">Aucun média</span>')
        except:
            return "-"
    media_count.short_description = 'Médias'
    
    # Actions personnalisées
    def mark_as_available(self, request, queryset):
        """Action pour marquer les biens comme disponibles"""
        updated = queryset.update(occupancy_status='available')
        self.message_user(request, f"{updated} bien(s) marqué(s) comme disponible(s).")
    mark_as_available.short_description = "Marquer comme disponibles"
    
    def mark_as_maintenance(self, request, queryset):
        """Action pour marquer les biens en maintenance"""
        updated = queryset.update(occupancy_status='maintenance')
        self.message_user(request, f"{updated} bien(s) marqué(s) en maintenance.")
    mark_as_maintenance.short_description = "Marquer en maintenance"
    
    def mark_as_occupied(self, request, queryset):
        """Action pour marquer les biens comme occupés"""
        updated = queryset.update(occupancy_status='occupied')
        self.message_user(request, f"{updated} bien(s) marqué(s) comme occupé(s).")
    mark_as_occupied.short_description = "Marquer comme occupés"
    
    # Optimisation des requêtes
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related(
            'landlord', 'landlord__user'
        ).prefetch_related(
            'media', 'contracts'
        ).annotate(
            media_count=Count('media')
        )
    
    # Personnalisation des formulaires
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Personnalise les champs de clé étrangère"""
        if db_field.name == "landlord":
            # Optimiser la requête pour les bailleurs
            kwargs["queryset"] = db_field.related_model.objects.select_related('user')
            kwargs["empty_label"] = "Sélectionner un bailleur"
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    # Interface améliorée
    def get_readonly_fields(self, request, obj=None):
        """Champs en lecture seule selon le contexte"""
        readonly_fields = list(self.readonly_fields)
        
        # Si le bien a un contrat actif, empêcher la modification de certains champs
        if obj and hasattr(obj, 'current_contract') and obj.current_contract:
            readonly_fields.extend(['base_rent', 'charges', 'security_deposit'])
        
        return readonly_fields


@admin.register(PropertyMedia)
class PropertyMediaAdmin(admin.ModelAdmin):
    list_display = (
        'property', 'media_type', 'title', 'is_main', 
        'order', 'file_link', 'date_uploaded'
    )
    list_filter = ('media_type', 'is_main', 'date_uploaded')
    search_fields = ('property__name', 'property__reference', 'title', 'description')
    readonly_fields = ('date_uploaded',)
    
    fieldsets = (
        ('Bien et type', {
            'fields': ('property', 'media_type')
        }),
        ('Fichier', {
            'fields': ('file', 'title', 'description')
        }),
        ('Paramètres d\'affichage', {
            'fields': ('is_main', 'order')
        }),
        ('Métadonnées', {
            'fields': ('date_uploaded',),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_main', 'unmark_as_main']
    
    def file_link(self, obj):
        """Affiche un lien vers le fichier"""
        if obj.file:
            return format_html(
                '<a href="{}" target="_blank" title="Ouvrir le fichier">📁 Voir fichier</a>',
                obj.file.url
            )
        return "-"
    file_link.short_description = 'Fichier'
    
    def mark_as_main(self, request, queryset):
        """Action pour marquer comme média principal"""
        updated = 0
        for media in queryset:
            # D'abord, enlever le statut principal des autres médias du même bien
            PropertyMedia.objects.filter(
                property=media.property,
                media_type=media.media_type
            ).update(is_main=False)
            
            # Puis marquer celui-ci comme principal
            media.is_main = True
            media.save()
            updated += 1
        
        self.message_user(request, f"{updated} média(s) marqué(s) comme principal(aux).")
    mark_as_main.short_description = "Marquer comme média principal"
    
    def unmark_as_main(self, request, queryset):
        """Action pour enlever le statut de média principal"""
        updated = queryset.update(is_main=False)
        self.message_user(request, f"{updated} média(s) ne sont plus principaux.")
    unmark_as_main.short_description = "Enlever le statut principal"
    
    # Optimisation des requêtes
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related('property')
    
    # Personnalisation des formulaires
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Personnalise les champs de clé étrangère"""
        if db_field.name == "property":
            # Améliorer l'affichage des propriétés
            kwargs["queryset"] = db_field.related_model.objects.select_related('landlord__user')
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# Configuration pour améliorer l'affichage global
admin.site.site_header = "Seyni Properties - Gestion Immobilière"
admin.site.site_title = "Seyni Properties"
admin.site.index_title = "Administration des Biens Immobiliers"