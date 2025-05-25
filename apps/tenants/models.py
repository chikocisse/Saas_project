from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import RegexValidator
from apps.core.models import BaseModel

User = get_user_model()


class Tenant(BaseModel):
    """Modèle pour les locataires"""
    
    # Relation OneToOne avec User
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='tenant_profile'
    )
    
    # Informations personnelles
    date_entree = models.DateField(
        verbose_name="Date d'entrée",
        help_text="Date d'entrée du locataire"
    )
    
    piece_identite = models.CharField(
        max_length=50,
        verbose_name="Pièce d'identité",
        help_text="Numéro de la pièce d'identité"
    )
    
    situation_professionnelle = models.CharField(
        max_length=100,
        verbose_name="Situation professionnelle",
        blank=True
    )
    
    # Informations sur le garant
    garant_nom = models.CharField(
        max_length=100,
        verbose_name="Nom du garant",
        blank=True
    )
    
    garant_telephone = models.CharField(
        max_length=20,
        verbose_name="Téléphone du garant",
        validators=[RegexValidator(
            regex=r'^\+?1?\d{8,15}$',
            message="Numéro de téléphone invalide"
        )],
        blank=True
    )
    
    garant_adresse = models.TextField(
        verbose_name="Adresse du garant",
        blank=True
    )
    
    # Informations complémentaires
    revenus_mensuels = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Revenus mensuels",
        null=True,
        blank=True
    )
    
    nombre_personnes = models.PositiveIntegerField(
        default=1,
        verbose_name="Nombre de personnes dans le logement"
    )
    
    # Statut
    statut = models.CharField(
        max_length=20,
        choices=[
            ('actif', 'Actif'),
            ('inactif', 'Inactif'),
            ('suspendu', 'Suspendu'),
        ],
        default='actif',
        verbose_name="Statut"
    )
    
    # Métadonnées
    notes = models.TextField(
        verbose_name="Notes internes",
        blank=True,
        help_text="Notes internes sur le locataire"
    )
    
    class Meta:
        verbose_name = "Locataire"
        verbose_name_plural = "Locataires"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['date_entree']),
            models.Index(fields=['statut']),
            models.Index(fields=['piece_identite']),
        ]
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.piece_identite}"
    
    @property
    def full_name(self):
        """Retourne le nom complet du locataire"""
        return self.user.get_full_name()
    
    @property
    def active_contracts(self):
        """Retourne les contrats actifs du locataire"""
        from apps.contracts.models import RentalContract
        return RentalContract.objects.filter(
            locataire=self,
            statut='actif'
        )
    
    @property
    def current_properties(self):
        """Retourne les biens actuellement loués"""
        return [contract.bien for contract in self.active_contracts]
    
    def get_payment_history(self):
        """Retourne l'historique des paiements"""
        from apps.payments.models import Payment
        return Payment.objects.filter(
            facture__contrat__locataire=self
        ).order_by('-date_paiement')
    
    def get_total_paid_amount(self):
        """Retourne le montant total payé par le locataire"""
        from django.db.models import Sum
        from apps.payments.models import Payment
        
        total = Payment.objects.filter(
            facture__contrat__locataire=self,
            statut='valide'
        ).aggregate(Sum('montant'))['montant__sum']
        
        return total or 0
    
    def has_pending_payments(self):
        """Vérifie s'il y a des paiements en attente"""
        from apps.payments.models import Invoice
        return Invoice.objects.filter(
            contrat__locataire=self,
            statut__in=['emise', 'en_retard']
        ).exists()
    
    def get_interventions(self):
        """Retourne les interventions liées au locataire"""
        from apps.maintenance.models import Intervention
        return Intervention.objects.filter(
            locataire=self
        ).order_by('-date_signalement')