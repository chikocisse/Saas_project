from django.db import models
from django.conf import settings

class Landlord(models.Model):
    """Modèle pour les bailleurs"""
    
    LANDLORD_TYPES = [
        ('individual', 'Particulier'),
        ('company', 'Entreprise'),
    ]
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        verbose_name="Utilisateur"
    )
    
    landlord_type = models.CharField(
        max_length=20, 
        choices=LANDLORD_TYPES, 
        default='individual',
        verbose_name="Type de bailleur"
    )
    
    company_name = models.CharField(
        max_length=200, 
        blank=True,
        verbose_name="Nom de l'entreprise"
    )
    
    siret_number = models.CharField(
        max_length=14, 
        blank=True,
        verbose_name="Numéro SIRET"
    )
    
    tax_address = models.TextField(
        blank=True,
        verbose_name="Adresse fiscale"
    )
    
    commission_rate = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=10.00,
        verbose_name="Taux de commission (%)"
    )
    
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Bailleur"
        verbose_name_plural = "Bailleurs"
    
    def __str__(self):
        if self.company_name:
            return f"{self.company_name} ({self.user.get_full_name()})"
        return self.user.get_full_name() or self.user.username
    
    @property
    def total_properties(self):
        return self.properties.count()
    
    @property
    def active_contracts(self):
        return sum(prop.active_contracts.count() for prop in self.properties.all())