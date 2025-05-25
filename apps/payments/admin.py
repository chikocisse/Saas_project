from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.db.models import Sum
from decimal import Decimal
from .models import Invoice, Payment, PaymentReminder


class PaymentInline(admin.TabularInline):
    """Inline pour afficher les paiements dans les factures"""
    model = Payment
    extra = 0
    readonly_fields = ('numero_paiement', 'date_validation', 'validated_by')
    fields = (
        'numero_paiement', 'montant', 'date_paiement', 
        'moyen_paiement', 'statut', 'reference_transaction'
    )


class PaymentReminderInline(admin.TabularInline):
    """Inline pour afficher les rappels dans les factures"""
    model = PaymentReminder
    extra = 0
    readonly_fields = ('date_envoi',)
    fields = (
        'type_rappel', 'jours_avant_apres', 'date_prevue', 
        'statut', 'canal_envoye'
    )


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        'numero_facture', 'contrat_display', 'type_facture', 
        'montant_ttc', 'date_echeance', 'statut', 'payment_status'
    )
    list_filter = (
        'type_facture', 'statut', 'date_emission', 'date_echeance',
        'contrat__property__property_type', 'taux_tva'  # CORRIGÉ: property_type au lieu de type_bien
    )
    search_fields = (
        'numero_facture', 'contrat__contract_number',
        'contrat__tenant__user__username', 'contrat__tenant__user__first_name',
        'contrat__tenant__user__last_name', 'description'
    )
    readonly_fields = (
        'numero_facture', 'created_at', 'updated_at', 
        'payment_status', 'amount_paid', 'amount_remaining', 
        'is_overdue_display', 'days_overdue_display'
    )
    date_hierarchy = 'date_echeance'
    inlines = [PaymentInline, PaymentReminderInline]
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('numero_facture', 'contrat', 'type_facture')
        }),
        ('Période', {
            'fields': ('periode_debut', 'periode_fin')
        }),
        ('Montants', {
            'fields': ('montant_ht', 'taux_tva', 'montant_ttc')
        }),
        ('Dates et statut', {
            'fields': (
                'date_emission', 'date_echeance', 'statut',
                'is_overdue_display', 'days_overdue_display'
            )
        }),
        ('Paiements', {
            'fields': ('payment_status', 'amount_paid', 'amount_remaining'),
            'classes': ('collapse',)
        }),
        ('Détails', {
            'fields': ('description', 'fichier_pdf'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_issued', 'mark_as_overdue', 'generate_reminders']
    
    def contrat_display(self, obj):
        """Affichage personnalisé du contrat"""
        if obj.contrat:
            tenant_name = obj.contrat.tenant.user.get_full_name() or obj.contrat.tenant.user.username
            property_name = obj.contrat.property.name if hasattr(obj.contrat.property, 'name') else str(obj.contrat.property)  # CORRIGÉ: name au lieu de nom
            
            return format_html(
                '<a href="{}" title="Voir le contrat">{}</a><br>'
                '<small style="color: #666;">{} - {}</small>',
                reverse('admin:contracts_rentalcontract_change', args=[obj.contrat.pk]),
                obj.contrat.contract_number,
                tenant_name,
                property_name
            )
        return "-"
    contrat_display.short_description = 'Contrat'
    contrat_display.admin_order_field = 'contrat__contract_number'
    
    def payment_status(self, obj):
        """Affiche le statut des paiements"""
        paid = obj.amount_paid
        total = obj.montant_ttc
        remaining = obj.amount_remaining
        
        if obj.is_fully_paid:
            return format_html(
                '<span style="color: green; font-weight: bold;">✅ Payé intégralement</span><br>'
                '<small>{:,.0f} FCFA</small>',
                paid
            )
        elif paid > 0:
            percentage = (paid / total) * 100
            return format_html(
                '<span style="color: orange;">🔄 Partiellement payé ({:.0f}%)</span><br>'
                '<small>Payé: {:,.0f} FCFA | Reste: {:,.0f} FCFA</small>',
                percentage, paid, remaining
            )
        else:
            return format_html(
                '<span style="color: red;">❌ Non payé</span><br>'
                '<small>Montant: {:,.0f} FCFA</small>',
                total
            )
    payment_status.short_description = 'Statut paiement'
    
    def is_overdue_display(self, obj):
        """Affiche si la facture est en retard"""
        if obj.is_overdue:
            return format_html(
                '<span style="color: red; font-weight: bold;">⚠️ En retard</span>'
            )
        elif obj.statut == 'payee':
            return format_html(
                '<span style="color: green;">✅ Payée</span>'
            )
        else:
            return format_html(
                '<span style="color: blue;">📅 À venir</span>'
            )
    is_overdue_display.short_description = 'Échéance'
    
    def days_overdue_display(self, obj):
        """Affiche le nombre de jours de retard"""
        if obj.is_overdue:
            days = obj.days_overdue
            return format_html(
                '<span style="color: red; font-weight: bold;">{} jour(s)</span>',
                days
            )
        elif obj.statut != 'payee':
            days_until = (obj.date_echeance - timezone.now().date()).days
            if days_until <= 7:
                return format_html(
                    '<span style="color: orange;">Dans {} jour(s)</span>',
                    days_until
                )
            else:
                return format_html(
                    '<span style="color: green;">Dans {} jour(s)</span>',
                    days_until
                )
        return "-"
    days_overdue_display.short_description = 'Jours restants/retard'
    
    # Actions personnalisées
    def mark_as_issued(self, request, queryset):
        """Action pour marquer les factures comme émises"""
        updated = queryset.filter(statut='brouillon').update(
            statut='emise',
            date_emission=timezone.now().date()
        )
        self.message_user(request, f"{updated} facture(s) émise(s).")
    mark_as_issued.short_description = "Marquer comme émises"
    
    def mark_as_overdue(self, request, queryset):
        """Action pour marquer les factures en retard"""
        today = timezone.now().date()
        updated = queryset.filter(
            statut='emise',
            date_echeance__lt=today
        ).update(statut='en_retard')
        self.message_user(request, f"{updated} facture(s) marquée(s) en retard.")
    mark_as_overdue.short_description = "Marquer les factures échues en retard"
    
    def generate_reminders(self, request, queryset):
        """Action pour générer les rappels de paiement"""
        count = 0
        for invoice in queryset.filter(statut__in=['emise', 'en_retard']):
            # Logique de génération des rappels
            count += 1
        
        self.message_user(
            request, 
            f"Rappels générés pour {count} facture(s). "
            "Fonctionnalité à implémenter complètement."
        )
    generate_reminders.short_description = "Générer les rappels de paiement"
    
    # Optimisation des requêtes
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related(
            'contrat', 'contrat__tenant', 'contrat__tenant__user', 'contrat__property'
        ).prefetch_related('paiements')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'numero_paiement', 'facture_display', 'montant',
        'date_paiement', 'moyen_paiement', 'statut', 'validated_by'
    )
    list_filter = (
        'statut', 'moyen_paiement', 'date_paiement',
        'facture__type_facture', 'validated_by'
    )
    search_fields = (
        'numero_paiement', 'facture__numero_facture',
        'reference_transaction', 'commentaire'
    )
    readonly_fields = (
        'numero_paiement', 'created_at', 'updated_at',
        'date_validation', 'validated_by'
    )
    date_hierarchy = 'date_paiement'
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('numero_paiement', 'facture', 'montant', 'date_paiement')
        }),
        ('Méthode de paiement', {
            'fields': ('moyen_paiement', 'reference_transaction')
        }),
        ('Statut et validation', {
            'fields': ('statut', 'validated_by', 'date_validation')
        }),
        ('Détails', {
            'fields': ('commentaire', 'recu_fichier'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['validate_payments', 'refund_payments']
    
    def facture_display(self, obj):
        """Affichage personnalisé de la facture"""
        if obj.facture:
            return format_html(
                '<a href="{}" title="Voir la facture">{}</a><br>'
                '<small style="color: #666;">{} - {:,.0f} FCFA</small>',
                reverse('admin:payments_invoice_change', args=[obj.facture.pk]),
                obj.facture.numero_facture,
                obj.facture.type_facture.title(),
                obj.facture.montant_ttc
            )
        return "-"
    facture_display.short_description = 'Facture'
    facture_display.admin_order_field = 'facture__numero_facture'
    
    def validate_payments(self, request, queryset):
        """Action pour valider les paiements"""
        updated = 0
        for payment in queryset.filter(statut='en_attente'):
            payment.validate_payment(request.user)
            updated += 1
        
        self.message_user(request, f"{updated} paiement(s) validé(s).")
    validate_payments.short_description = "Valider les paiements sélectionnés"
    
    def refund_payments(self, request, queryset):
        """Action pour rembourser les paiements"""
        updated = 0
        for payment in queryset.filter(statut='valide'):
            payment.refund_payment("Remboursement via admin")
            updated += 1
        
        self.message_user(request, f"{updated} paiement(s) remboursé(s).")
    refund_payments.short_description = "Rembourser les paiements sélectionnés"
    
    # Optimisation des requêtes
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related(
            'facture', 'facture__contrat', 'validated_by'
        )


@admin.register(PaymentReminder)
class PaymentReminderAdmin(admin.ModelAdmin):
    list_display = (
        'facture_display', 'type_rappel', 'date_prevue',
        'statut', 'canal_envoye', 'date_envoi'
    )
    list_filter = (
        'type_rappel', 'statut', 'canal_envoye',
        'date_prevue', 'date_envoi'
    )
    search_fields = (
        'facture__numero_facture',
        'facture__contrat__tenant__user__username',
        'message_envoye'
    )
    readonly_fields = ('created_at', 'updated_at', 'date_envoi')
    date_hierarchy = 'date_prevue'
    
    fieldsets = (
        ('Facture et type', {
            'fields': ('facture', 'type_rappel', 'jours_avant_apres')
        }),
        ('Programmation', {
            'fields': ('date_prevue', 'statut')
        }),
        ('Envoi', {
            'fields': ('date_envoi', 'canal_envoye', 'message_envoye'),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_sent', 'cancel_reminders']
    
    def facture_display(self, obj):
        """Affichage personnalisé de la facture"""
        if obj.facture:
            tenant_name = obj.facture.contrat.tenant.user.get_full_name()
            return format_html(
                '<a href="{}" title="Voir la facture">{}</a><br>'
                '<small style="color: #666;">{}</small>',
                reverse('admin:payments_invoice_change', args=[obj.facture.pk]),
                obj.facture.numero_facture,
                tenant_name
            )
        return "-"
    facture_display.short_description = 'Facture'
    facture_display.admin_order_field = 'facture__numero_facture'
    
    def mark_as_sent(self, request, queryset):
        """Action pour marquer les rappels comme envoyés"""
        updated = queryset.filter(statut='programme').update(
            statut='envoye',
            date_envoi=timezone.now()
        )
        self.message_user(request, f"{updated} rappel(s) marqué(s) comme envoyé(s).")
    mark_as_sent.short_description = "Marquer comme envoyés"
    
    def cancel_reminders(self, request, queryset):
        """Action pour annuler les rappels"""
        updated = queryset.filter(statut='programme').update(statut='annule')
        self.message_user(request, f"{updated} rappel(s) annulé(s).")
    cancel_reminders.short_description = "Annuler les rappels"
    
    # Optimisation des requêtes
    def get_queryset(self, request):
        """Optimise les requêtes"""
        return super().get_queryset(request).select_related(
            'facture', 'facture__contrat', 'facture__contrat__tenant__user'
        )