from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.core.models import BaseModel
from apps.core.utils import generate_unique_reference

User = get_user_model()


class Invoice(BaseModel):
    """Modèle pour les factures"""
    
    numero_facture = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Numéro de facture",
        help_text="Généré automatiquement"
    )
    
    contrat = models.ForeignKey(
        'contracts.RentalContract',
        on_delete=models.CASCADE,
        related_name='factures',
        verbose_name="Contrat"
    )
    
    type_facture = models.CharField(
        max_length=20,
        choices=[
            ('loyer', 'Loyer'),
            ('charges', 'Charges'),
            ('penalites', 'Pénalités'),
            ('autres', 'Autres'),
        ],
        default='loyer',
        verbose_name="Type de facture"
    )
    
    # Périodes
    periode_debut = models.DateField(
        verbose_name="Début de période"
    )
    
    periode_fin = models.DateField(
        verbose_name="Fin de période"
    )
    
    # Montants
    montant_ht = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant HT"
    )
    
    taux_tva = models.DecimalField(
        max_digits=5,  
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Taux TVA (%)"
    )
    
    montant_ttc = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant TTC"
    )
    
    # Statut et dates
    statut = models.CharField(
        max_length=20,
        choices=[
            ('brouillon', 'Brouillon'),
            ('emise', 'Émise'),
            ('payee', 'Payée'),
            ('en_retard', 'En retard'),
            ('annulee', 'Annulée'),
        ],
        default='brouillon',
        verbose_name="Statut"
    )
    
    date_emission = models.DateField(
        verbose_name="Date d'émission",
        null=True,
        blank=True
    )
    
    date_echeance = models.DateField(
        verbose_name="Date d'échéance"
    )
    
    # Détails
    description = models.TextField(
        verbose_name="Description",
        blank=True
    )
    
    fichier_pdf = models.FileField(
        upload_to='invoices/pdf/',
        verbose_name="Fichier PDF",
        blank=True,
        null=True
    )
    
    class Meta:
        verbose_name = "Facture"
        verbose_name_plural = "Factures"
        ordering = ['-date_emission', '-created_at']
        indexes = [
            models.Index(fields=['numero_facture']),
            models.Index(fields=['statut']),
            models.Index(fields=['date_echeance']),
            models.Index(fields=['type_facture']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.numero_facture:
            self.numero_facture = generate_unique_reference('FAC')
        
        # Calcul automatique du montant TTC
        if self.montant_ht and self.taux_tva:
            self.montant_ttc = self.montant_ht * (1 + self.taux_tva / 100)
        elif self.montant_ht and not self.taux_tva:
            self.montant_ttc = self.montant_ht
            
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.numero_facture} - {self.contrat.locataire.user.get_full_name()}"
    
    @property
    def is_overdue(self):
        """Vérifie si la facture est en retard"""
        from django.utils import timezone
        return (
            self.statut in ['emise', 'en_retard'] and 
            self.date_echeance < timezone.now().date()
        )
    
    @property
    def days_overdue(self):
        """Nombre de jours de retard"""
        if not self.is_overdue:
            return 0
        from django.utils import timezone
        return (timezone.now().date() - self.date_echeance).days
    
    @property
    def amount_paid(self):
        """Montant déjà payé"""
        return self.paiements.filter(statut='valide').aggregate(
            models.Sum('montant')
        )['montant__sum'] or Decimal('0.00')
    
    @property
    def amount_remaining(self):
        """Montant restant à payer"""
        return self.montant_ttc - self.amount_paid
    
    @property
    def is_fully_paid(self):
        """Vérifie si la facture est entièrement payée"""
        return self.amount_remaining <= Decimal('0.00')


class Payment(BaseModel):
    """Modèle pour les paiements"""
    
    numero_paiement = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Numéro de paiement",
        help_text="Généré automatiquement"
    )
    
    facture = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='paiements',
        verbose_name="Facture"
    )
    
    montant = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant"
    )
    
    date_paiement = models.DateField(
        verbose_name="Date de paiement"
    )
    
    moyen_paiement = models.CharField(
        max_length=20,
        choices=[
            ('especes', 'Espèces'),
            ('virement', 'Virement'),
            ('orange_money', 'Orange Money'),
            ('wave', 'Wave'),
            ('cheque', 'Chèque'),
        ],
        verbose_name="Moyen de paiement"
    )
    
    reference_transaction = models.CharField(
        max_length=100,
        verbose_name="Référence de transaction",
        blank=True,
        help_text="Référence fournie par le prestataire de paiement"
    )
    
    statut = models.CharField(
        max_length=20,
        choices=[
            ('en_attente', 'En attente'),
            ('valide', 'Validé'),
            ('refuse', 'Refusé'),
            ('rembourse', 'Remboursé'),
        ],
        default='en_attente',
        verbose_name="Statut"
    )
    
    commentaire = models.TextField(
        verbose_name="Commentaire",
        blank=True
    )
    
    recu_fichier = models.FileField(
        upload_to='payments/receipts/',
        verbose_name="Reçu de paiement",
        blank=True,
        null=True
    )
    
    # Validation
    validated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='validated_payments',
        verbose_name="Validé par"
    )
    
    date_validation = models.DateTimeField(
        verbose_name="Date de validation",
        null=True,
        blank=True
    )
    
    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ['-date_paiement', '-created_at']
        indexes = [
            models.Index(fields=['numero_paiement']),
            models.Index(fields=['statut']),
            models.Index(fields=['date_paiement']),
            models.Index(fields=['moyen_paiement']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.numero_paiement:
            self.numero_paiement = generate_unique_reference('PAY')
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.numero_paiement} - {self.montant}€ - {self.facture.numero_facture}"
    
    def validate_payment(self, validated_by):
        """Valide le paiement"""
        from django.utils import timezone
        
        self.statut = 'valide'
        self.validated_by = validated_by
        self.date_validation = timezone.now()
        self.save()
        
        # Mettre à jour le statut de la facture si entièrement payée
        if self.facture.is_fully_paid:
            self.facture.statut = 'payee'
            self.facture.save()
    
    def refund_payment(self, reason=""):
        """Rembourse le paiement"""
        self.statut = 'rembourse'
        if reason:
            self.commentaire = f"{self.commentaire}\nRemboursement: {reason}".strip()
        self.save()
        
        # Remettre la facture en statut émise
        if self.facture.statut == 'payee':
            self.facture.statut = 'emise'
            self.facture.save()


class PaymentReminder(BaseModel):
    """Modèle pour les rappels de paiement"""
    
    facture = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='rappels',
        verbose_name="Facture"
    )
    
    type_rappel = models.CharField(
        max_length=20,
        choices=[
            ('avant_echeance', 'Avant échéance'),
            ('echeance', 'À échéance'),
            ('apres_echeance', 'Après échéance'),
        ],
        verbose_name="Type de rappel"
    )
    
    jours_avant_apres = models.IntegerField(
        verbose_name="Jours avant/après échéance",
        help_text="Positif pour après, négatif pour avant"
    )
    
    date_prevue = models.DateField(
        verbose_name="Date prévue d'envoi"
    )
    
    statut = models.CharField(
        max_length=20,
        choices=[
            ('programme', 'Programmé'),
            ('envoye', 'Envoyé'),
            ('echec', 'Échec'),
            ('annule', 'Annulé'),
        ],
        default='programme',
        verbose_name="Statut"
    )
    
    date_envoi = models.DateTimeField(
        verbose_name="Date d'envoi",
        null=True,
        blank=True
    )
    
    canal_envoye = models.CharField(
        max_length=20,
        choices=[
            ('sms', 'SMS'),
            ('whatsapp', 'WhatsApp'),
            ('email', 'Email'),
        ],
        blank=True,
        verbose_name="Canal d'envoi"
    )
    
    message_envoye = models.TextField(
        verbose_name="Message envoyé",
        blank=True
    )
    
    class Meta:
        verbose_name = "Rappel de paiement"
        verbose_name_plural = "Rappels de paiement"
        ordering = ['-date_prevue']
        unique_together = [['facture', 'type_rappel', 'jours_avant_apres']]
    
    def __str__(self):
        return f"Rappel {self.type_rappel} - {self.facture.numero_facture}"