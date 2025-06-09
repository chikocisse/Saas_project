from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from apps.core.models import BaseModel
from apps.core.utils import generate_unique_reference

User = get_user_model()


# apps/maintenance/models.py - Version corrigée
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from apps.core.models import BaseModel
from apps.core.utils import generate_unique_reference

User = get_user_model()


class Intervention(BaseModel):
    """Modèle pour les interventions de maintenance"""
    
    # Numéro unique généré automatiquement
    numero_intervention = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Numéro d'intervention",
        help_text="Généré automatiquement"
    )
    
    # Informations de base
    titre = models.CharField(
        max_length=200,
        verbose_name="Titre"
    )
    
    description = models.TextField(
        verbose_name="Description",
        blank=True
    )
    
    type_intervention = models.CharField(
        max_length=30,
        choices=[
            ('plomberie', 'Plomberie'),
            ('electricite', 'Électricité'),
            ('menage', 'Ménage'),
            ('reparation', 'Réparation'),
            ('peinture', 'Peinture'),
            ('serrurerie', 'Serrurerie'),
            ('climatisation', 'Climatisation'),
            ('jardinage', 'Jardinage'),
            ('securite', 'Sécurité'),
            ('autres', 'Autres'),
        ],
        verbose_name="Type d'intervention"
    )
    
    priorite = models.CharField(
        max_length=15,
        choices=[
            ('basse', 'Basse'),
            ('normale', 'Normale'),
            ('haute', 'Haute'),
            ('urgente', 'Urgente'),
        ],
        default='normale',
        verbose_name="Priorité"
    )
    
    # Relations
    bien = models.ForeignKey(
        'properties.Property',
        on_delete=models.CASCADE,
        related_name='interventions',
        verbose_name="Bien concerné"
    )
    
    locataire = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='interventions_signalees',
        verbose_name="Locataire",
        help_text="Peut être null pour signalement interne"
    )
    
    technicien = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='interventions_assignees',
        verbose_name="Technicien assigné",
        limit_choices_to={'user_type': 'technicien'}
    )
    
    # Dates et planning
    date_signalement = models.DateTimeField(
        verbose_name="Date de signalement"
    )
    
    date_assignation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date d'assignation"
    )
    
    date_debut = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de début"
    )
    
    date_fin = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de fin"
    )
    
    # Statut
    statut = models.CharField(
        max_length=15,
        choices=[
            ('signale', 'Signalé'),
            ('assigne', 'Assigné'),
            ('en_cours', 'En cours'),
            ('complete', 'Complété'),
            ('annule', 'Annulé'),
        ],
        default='signale',
        verbose_name="Statut"
    )
    
    # Coûts
    cout_estime = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Coût estimé (FCFA)"
    )
    
    cout_reel = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Coût réel (FCFA)"
    )
    
    # Commentaires et rapports
    commentaire_technicien = models.TextField(
        verbose_name="Commentaire du technicien",
        blank=True
    )
    
    commentaire_locataire = models.TextField(
        verbose_name="Commentaire du locataire",
        blank=True
    )
    
    # Satisfaction (note de 1 à 5)
    satisfaction_locataire = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Satisfaction locataire (1-5)"
    )
    
    class Meta:
        verbose_name = "Intervention"
        verbose_name_plural = "Interventions"
        ordering = ['-date_signalement']
        indexes = [
            models.Index(fields=['numero_intervention']),
            models.Index(fields=['statut']),
            models.Index(fields=['priorite']),
            models.Index(fields=['type_intervention']),
            models.Index(fields=['date_signalement']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.numero_intervention:
            self.numero_intervention = generate_unique_reference('INT')
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.numero_intervention} - {self.titre}"
    
    @property
    def is_overdue(self):
        """Vérifie si l'intervention est en retard"""
        from django.utils import timezone
        # Une intervention est en retard si elle est signalée depuis plus de 2 jours
        # et n'est pas encore terminée
        if self.statut in ['signale', 'assigne', 'en_cours']:
            return self.date_signalement < timezone.now() - timezone.timedelta(days=2)
        return False
    
    @property
    def duree_intervention(self):
        """Calcule la durée de l'intervention en minutes"""
        if self.date_debut and self.date_fin:
            delta = self.date_fin - self.date_debut
            return int(delta.total_seconds() / 60)
        return None
    
    def assign_to_technician(self, technicien):
        """Assigne l'intervention à un technicien"""
        from django.utils import timezone
        
        self.technicien = technicien
        self.statut = 'assigne'
        self.date_assignation = timezone.now()
        self.save()
    
    def start_intervention(self):
        """Démarre l'intervention"""
        from django.utils import timezone
        
        if self.statut == 'assigne':
            self.statut = 'en_cours'
            self.date_debut = timezone.now()
            self.save()
            return True
        return False
    
    def complete_intervention(self, commentaire="", cout_reel=None):
        """Termine l'intervention"""
        from django.utils import timezone
        
        if self.statut == 'en_cours':
            self.statut = 'complete'
            self.date_fin = timezone.now()
            if commentaire:
                self.commentaire_technicien = commentaire
            if cout_reel:
                self.cout_reel = cout_reel
            self.save()
            return True
        return False
    
    def rate_satisfaction(self, rating, commentaire=""):
        """Évalue la satisfaction"""
        if 1 <= rating <= 5:
            self.satisfaction_locataire = rating
            if commentaire:
                self.commentaire_locataire = commentaire
            self.save()
            return True
        return False


class InterventionMedia(BaseModel):
    """Modèle pour les médias associés aux interventions"""
    
    intervention = models.ForeignKey(
        Intervention,
        on_delete=models.CASCADE,
        related_name='medias',
        verbose_name="Intervention"
    )
    
    type_media = models.CharField(
        max_length=20,
        choices=[
            ('photo_avant', 'Photo avant'),
            ('photo_apres', 'Photo après'),
            ('facture', 'Facture'),
            ('rapport', 'Rapport'),
            ('autre', 'Autre'),
        ],
        verbose_name="Type de média"
    )
    
    fichier = models.FileField(
        upload_to='interventions/media/',
        verbose_name="Fichier"
    )
    
    description = models.CharField(
        max_length=200,
        verbose_name="Description",
        blank=True
    )
    
    date_upload = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date d'upload"
    )
    
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Uploadé par"
    )
    
    class Meta:
        verbose_name = "Média d'intervention"
        verbose_name_plural = "Médias d'interventions"
        ordering = ['-date_upload']
    
    def __str__(self):
        return f"{self.intervention.numero_intervention} - {self.get_type_media_display()}"


class MaintenanceSchedule(BaseModel):
    """Modèle pour la maintenance préventive programmée"""
    
    bien = models.ForeignKey(
        'properties.Property',
        on_delete=models.CASCADE,
        related_name='maintenances_programmees',
        verbose_name="Bien immobilier"
    )
    
    type_maintenance = models.CharField(
        max_length=30,
        choices=[
            ('revision_annuelle', 'Révision annuelle'),
            ('nettoyage_mensuel', 'Nettoyage mensuel'),
            ('inspection_trimestre', 'Inspection trimestrielle'),
            ('verification_equipement', 'Vérification équipements'),
            ('entretien_jardin', 'Entretien jardin'),
            ('autres', 'Autres'),
        ],
        verbose_name="Type de maintenance"
    )
    
    titre = models.CharField(
        max_length=200,
        verbose_name="Titre"
    )
    
    description = models.TextField(
        verbose_name="Description",
        blank=True
    )
    
    frequence = models.CharField(
        max_length=20,
        choices=[
            ('hebdomadaire', 'Hebdomadaire'),
            ('mensuel', 'Mensuel'),
            ('trimestriel', 'Trimestriel'),
            ('semestriel', 'Semestriel'),
            ('annuel', 'Annuel'),
        ],
        verbose_name="Fréquence"
    )
    
    prochaine_maintenance = models.DateField(
        verbose_name="Prochaine maintenance"
    )
    
    technicien_assigne = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='maintenances_assignees',
        verbose_name="Technicien assigné",
        limit_choices_to={'user_type__in': ['technicien', 'agent_terrain']}
    )
    
    cout_estime = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Coût estimé"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="Programmation active"
    )
    
    notes = models.TextField(
        verbose_name="Notes",
        blank=True
    )
    
    class Meta:
        verbose_name = "Maintenance programmée"
        verbose_name_plural = "Maintenances programmées"
        ordering = ['prochaine_maintenance']
        indexes = [
            models.Index(fields=['prochaine_maintenance']),
            models.Index(fields=['frequence']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.titre} - {self.bien.nom}"
    
    def generate_next_intervention(self):
        """Génère la prochaine intervention à partir de cette programmation"""
        from datetime import timedelta
        from django.utils import timezone
        
        if not self.is_active:
            return None
        
        # Créer l'intervention
        intervention = Intervention.objects.create(
            bien=self.bien,
            technicien=self.technicien_assigne,
            type_intervention='maintenance_preventive',
            priorite='normale',
            titre=self.titre,
            description=f"Maintenance programmée: {self.description}",
            statut='assigne' if self.technicien_assigne else 'signale',
            cout_estime=self.cout_estime,
        )
        
        # Calculer la prochaine date selon la fréquence
        if self.frequence == 'hebdomadaire':
            self.prochaine_maintenance += timedelta(weeks=1)
        elif self.frequence == 'mensuel':
            self.prochaine_maintenance += timedelta(days=30)
        elif self.frequence == 'trimestriel':
            self.prochaine_maintenance += timedelta(days=90)
        elif self.frequence == 'semestriel':
            self.prochaine_maintenance += timedelta(days=180)
        elif self.frequence == 'annuel':
            self.prochaine_maintenance += timedelta(days=365)
        
        self.save()
        return intervention


class InterventionChecklistItem(BaseModel):
    """Modèle pour les éléments de checklist d'intervention"""
    
    intervention = models.ForeignKey(
        Intervention,
        on_delete=models.CASCADE,
        related_name='checklist_items',
        verbose_name="Intervention"
    )
    
    description = models.CharField(
        max_length=200,
        verbose_name="Description de la tâche"
    )
    
    is_completed = models.BooleanField(
        default=False,
        verbose_name="Terminé"
    )
    
    ordre = models.PositiveIntegerField(
        default=0,
        verbose_name="Ordre"
    )
    
    notes = models.TextField(
        verbose_name="Notes",
        blank=True
    )
    
    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Terminé par"
    )
    
    date_completion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de completion"
    )
    
    class Meta:
        verbose_name = "Élément de checklist"
        verbose_name_plural = "Éléments de checklist"
        ordering = ['ordre', 'created_at']
    
    def __str__(self):
        status = "✓" if self.is_completed else "○"
        return f"{status} {self.description}"
    
    def mark_completed(self, completed_by=None):
        """Marque l'élément comme terminé"""
        from django.utils import timezone
        
        self.is_completed = True
        self.completed_by = completed_by
        self.date_completion = timezone.now()
        self.save()


class InterventionTemplate(BaseModel):
    """Modèle pour les templates d'intervention avec checklist prédéfinie"""
    
    nom = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nom du template"
    )
    
    type_intervention = models.CharField(
        max_length=30,
        choices=[
            ('plomberie', 'Plomberie'),
            ('electricite', 'Électricité'),
            ('menage', 'Ménage'),
            ('reparation', 'Réparation générale'),
            ('peinture', 'Peinture'),
            ('serrurerie', 'Serrurerie'),
            ('climatisation', 'Climatisation'),
            ('jardinage', 'Jardinage'),
            ('maintenance_preventive', 'Maintenance préventive'),
            ('autres', 'Autres'),
        ],
        verbose_name="Type d'intervention"
    )
    
    description = models.TextField(
        verbose_name="Description",
        blank=True
    )
    
    duree_estimee = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Durée estimée (minutes)"
    )
    
    cout_estime = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Coût estimé"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="Template actif"
    )
    
    class Meta:
        verbose_name = "Template d'intervention"
        verbose_name_plural = "Templates d'intervention"
        ordering = ['nom']
    
    def __str__(self):
        return self.nom
    
    def apply_to_intervention(self, intervention):
        """Applique ce template à une intervention"""
        # Copier les informations du template
        if self.duree_estimee and not intervention.cout_estime:
            intervention.cout_estime = self.cout_estime
        
        intervention.save()
        
        # Créer les éléments de checklist
        for item_template in self.checklist_template_items.all():
            InterventionChecklistItem.objects.create(
                intervention=intervention,
                description=item_template.description,
                ordre=item_template.ordre,
            )


class InterventionTemplateChecklistItem(BaseModel):
    """Modèle pour les éléments de checklist des templates"""
    
    template = models.ForeignKey(
        InterventionTemplate,
        on_delete=models.CASCADE,
        related_name='checklist_template_items',
        verbose_name="Template"
    )
    
    description = models.CharField(
        max_length=200,
        verbose_name="Description de la tâche"
    )
    
    ordre = models.PositiveIntegerField(
        default=0,
        verbose_name="Ordre"
    )
    
    is_obligatoire = models.BooleanField(
        default=False,
        verbose_name="Obligatoire"
    )
    
    class Meta:
        verbose_name = "Élément de template checklist"
        verbose_name_plural = "Éléments de template checklist"
        ordering = ['ordre']
    
    def __str__(self):
        obligatoire = "*" if self.is_obligatoire else ""
        return f"{self.ordre}. {self.description}{obligatoire}"