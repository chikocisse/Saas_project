from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone

class CustomUser(AbstractUser):
    """Modèle utilisateur personnalisé pour Seyni Properties"""
    
    USER_TYPES = [
        ('manager', 'Manager'),
        ('accountant', 'Comptable'),
        ('field_agent', 'Agent de terrain'),
        ('technician', 'Technicien'),
        ('tenant', 'Locataire'),
        ('landlord', 'Bailleur'),
    ]
    
    user_type = models.CharField(
        max_length=20, 
        choices=USER_TYPES, 
        default='tenant',
        verbose_name="Type d'utilisateur"
    )
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Le numéro de téléphone doit être au format: '+999999999'. Jusqu'à 15 chiffres autorisés."
    )
    phone = models.CharField(
        validators=[phone_regex], 
        max_length=17, 
        blank=True,
        verbose_name="Téléphone"
    )
    
    address = models.TextField(blank=True, verbose_name="Adresse")
    profile_picture = models.ImageField(
        upload_to='profiles/', 
        blank=True, 
        null=True,
        verbose_name="Photo de profil"
    )
    
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_user_type_display()})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class Locataire(models.Model):
    """Profil spécialisé pour les locataires"""
    
    SITUATION_PROFESSIONNELLE = [
        ('salarie', 'Salarié'),
        ('independant', 'Indépendant'),
        ('etudiant', 'Étudiant'),
        ('retraite', 'Retraité'),
        ('chomeur', 'Demandeur d\'emploi'),
        ('autre', 'Autre'),
    ]
    
    user = models.OneToOneField(
        CustomUser, 
        on_delete=models.CASCADE,
        verbose_name="Utilisateur"
    )
    date_entree = models.DateField(
        verbose_name="Date d'entrée",
        help_text="Date d'entrée dans le logement"
    )
    piece_identite = models.CharField(
        max_length=50,
        verbose_name="Numéro pièce d'identité",
        help_text="CNI, Passeport, etc."
    )
    situation_pro = models.CharField(
        max_length=20,
        choices=SITUATION_PROFESSIONNELLE,
        verbose_name="Situation professionnelle"
    )
    garant_nom = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Nom du garant"
    )
    garant_tel = models.CharField(
        max_length=17,
        blank=True,
        verbose_name="Téléphone du garant"
    )
    
    class Meta:
        verbose_name = "Locataire"
        verbose_name_plural = "Locataires"
    
    def __str__(self):
        return f"Locataire: {self.user.get_full_name() or self.user.username}"


class Bailleur(models.Model):
    """Profil spécialisé pour les bailleurs"""
    
    TYPE_BAILLEUR = [
        ('particulier', 'Particulier'),
        ('entreprise', 'Entreprise'),
        ('sci', 'SCI'),
        ('autre', 'Autre'),
    ]
    
    user = models.OneToOneField(
        CustomUser, 
        on_delete=models.CASCADE,
        verbose_name="Utilisateur"
    )
    type_bailleur = models.CharField(
        max_length=20,
        choices=TYPE_BAILLEUR,
        default='particulier',
        verbose_name="Type de bailleur"
    )
    entreprise = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Nom de l'entreprise",
        help_text="Si bailleur entreprise"
    )
    numero_siret = models.CharField(
        max_length=14,
        blank=True,
        verbose_name="Numéro SIRET",
        help_text="Pour les entreprises"
    )
    adresse_fiscale = models.TextField(
        blank=True,
        verbose_name="Adresse fiscale",
        help_text="Adresse pour les documents fiscaux"
    )
    
    class Meta:
        verbose_name = "Bailleur"
        verbose_name_plural = "Bailleurs"
    
    def __str__(self):
        if self.entreprise:
            return f"Bailleur: {self.entreprise}"
        return f"Bailleur: {self.user.get_full_name() or self.user.username}"


class Employe(models.Model):
    """Profil spécialisé pour les employés"""
    
    SPECIALITES = [
        ('menage', 'Ménage'),
        ('plomberie', 'Plomberie'),
        ('electricite', 'Électricité'),
        ('peinture', 'Peinture'),
        ('jardinage', 'Jardinage'),
        ('securite', 'Sécurité'),
        ('maintenance', 'Maintenance générale'),
        ('commercial', 'Commercial'),
        ('administratif', 'Administratif'),
    ]
    
    STATUTS = [
        ('actif', 'Actif'),
        ('conge', 'En congé'),
        ('arret', 'Arrêt maladie'),
        ('suspendu', 'Suspendu'),
        ('demission', 'Démissionné'),
    ]
    
    user = models.OneToOneField(
        CustomUser, 
        on_delete=models.CASCADE,
        verbose_name="Utilisateur"
    )
    specialite = models.CharField(
        max_length=20,
        choices=SPECIALITES,
        verbose_name="Spécialité"
    )
    date_embauche = models.DateField(
        verbose_name="Date d'embauche"
    )
    salaire = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name="Salaire mensuel",
        help_text="En FCFA"
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUTS,
        default='actif',
        verbose_name="Statut"
    )
    
    class Meta:
        verbose_name = "Employé"
        verbose_name_plural = "Employés"
    
    def __str__(self):
        return f"Employé: {self.user.get_full_name() or self.user.username} ({self.get_specialite_display()})"