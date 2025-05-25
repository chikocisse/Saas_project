from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.core.models import BaseModel
from apps.core.utils import generate_unique_reference

User = get_user_model()


class Employee(BaseModel):
    """Modèle pour les employés (techniciens, agents de terrain, etc.)"""
    
    # Relation OneToOne avec User
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='employee_profile'
    )
    
    # Informations professionnelles
    specialite = models.CharField(
        max_length=50,
        choices=[
            ('technique', 'Technique'),
            ('menage', 'Ménage'),
            ('jardinage', 'Jardinage'),
            ('peinture', 'Peinture'),
            ('plomberie', 'Plomberie'),
            ('electricite', 'Électricité'),
            ('serrurerie', 'Serrurerie'),
            ('climatisation', 'Climatisation'),
            ('polyvalent', 'Polyvalent'),
        ],
        verbose_name="Spécialité"
    )
    
    date_embauche = models.DateField(
        verbose_name="Date d'embauche"
    )
    
    salaire = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Salaire mensuel",
        null=True,
        blank=True
    )
    
    statut = models.CharField(
        max_length=20,
        choices=[
            ('actif', 'Actif'),
            ('inactif', 'Inactif'),
            ('conge', 'En congé'),
            ('maladie', 'Arrêt maladie'),
            ('suspendu', 'Suspendu'),
        ],
        default='actif',
        verbose_name="Statut"
    )
    
    # Informations de contact professionnelles
    telephone_professionnel = models.CharField(
        max_length=20,
        verbose_name="Téléphone professionnel",
        blank=True
    )
    
    # Compétences et évaluations
    niveau_competence = models.CharField(
        max_length=15,
        choices=[
            ('debutant', 'Débutant'),
            ('intermediaire', 'Intermédiaire'),
            ('avance', 'Avancé'),
            ('expert', 'Expert'),
        ],
        default='intermediaire',
        verbose_name="Niveau de compétence"
    )
    
    note_moyenne = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Note moyenne (sur 5)",
        help_text="Note basée sur les évaluations des interventions"
    )
    
    # Disponibilité
    is_available = models.BooleanField(
        default=True,
        verbose_name="Disponible"
    )
    
    # Métadonnées
    notes = models.TextField(
        verbose_name="Notes internes",
        blank=True
    )
    
    class Meta:
        verbose_name = "Employé"
        verbose_name_plural = "Employés"
        ordering = ['-date_embauche']
        indexes = [
            models.Index(fields=['specialite']),
            models.Index(fields=['statut']),
            models.Index(fields=['is_available']),
        ]
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.specialite}"
    
    @property
    def full_name(self):
        """Retourne le nom complet de l'employé"""
        return self.user.get_full_name()
    
    @property
    def active_tasks_count(self):
        """Nombre de tâches actives assignées"""
        return self.taches_assignees.filter(
            statut__in=['planifie', 'en_cours']
        ).count()
    
    @property
    def completed_interventions_count(self):
        """Nombre d'interventions complétées"""
        return self.interventions_assignees.filter(
            statut='complete'
        ).count()
    
    def get_current_workload(self):
        """Retourne la charge de travail actuelle"""
        return {
            'taches_planifiees': self.taches_assignees.filter(statut='planifie').count(),
            'taches_en_cours': self.taches_assignees.filter(statut='en_cours').count(),
            'interventions_assignees': self.interventions_assignees.filter(
                statut__in=['assigne', 'en_cours']
            ).count()
        }
    
    def calculate_average_rating(self):
        """Calcule et met à jour la note moyenne basée sur les interventions"""
        from django.db.models import Avg
        
        avg_rating = self.interventions_assignees.filter(
            satisfaction_locataire__isnull=False
        ).aggregate(
            avg=Avg('satisfaction_locataire')
        )['avg']
        
        if avg_rating:
            self.note_moyenne = round(avg_rating, 2)
            self.save(update_fields=['note_moyenne'])
        
        return self.note_moyenne
    
    def get_performance_stats(self, start_date=None, end_date=None):
        """Retourne les statistiques de performance"""
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        if not start_date:
            start_date = timezone.now().date() - timedelta(days=30)
        if not end_date:
            end_date = timezone.now().date()
        
        interventions = self.interventions_assignees.filter(
            date_signalement__date__range=[start_date, end_date]
        )
        
        stats = interventions.aggregate(
            total=Count('id'),
            completed=Count('id', filter=models.Q(statut='complete')),
            avg_satisfaction=Avg('satisfaction_locataire')
        )
        
        stats['completion_rate'] = (
            (stats['completed'] / stats['total'] * 100) 
            if stats['total'] > 0 else 0
        )
        
        return stats


class Task(BaseModel):
    """Modèle pour les tâches assignées aux employés"""
    
    titre = models.CharField(
        max_length=200,
        verbose_name="Titre"
    )
    
    description = models.TextField(
        verbose_name="Description",
        blank=True
    )
    
    type_tache = models.CharField(
        max_length=30,
        choices=[
            ('menage', 'Ménage'),
            ('visite', 'Visite d\'inspection'),
            ('maintenance_preventive', 'Maintenance préventive'),
            ('etat_lieux', 'État des lieux'),
            ('livraison', 'Livraison'),
            ('administrative', 'Tâche administrative'),
            ('autres', 'Autres'),
        ],
        verbose_name="Type de tâche"
    )
    
    bien = models.ForeignKey(
        'properties.Property',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='taches',
        verbose_name="Bien concerné",
        help_text="Peut être null pour les tâches générales"
    )
    
    assigne_a = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='taches_assignees',
        verbose_name="Assigné à",
        limit_choices_to={'user_type__in': ['agent_terrain', 'technicien']}
    )
    
    cree_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='taches_creees',
        verbose_name="Créé par"
    )
    
    # Planification
    date_prevue = models.DateTimeField(
        verbose_name="Date prévue"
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
    
    duree_estimee = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Durée estimée (minutes)"
    )
    
    # Statut et priorité
    statut = models.CharField(
        max_length=15,
        choices=[
            ('planifie', 'Planifiée'),
            ('en_cours', 'En cours'),
            ('complete', 'Complétée'),
            ('annule', 'Annulée'),
        ],
        default='planifie',
        verbose_name="Statut"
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
    
    # Récurrence
    is_recurrente = models.BooleanField(
        default=False,
        verbose_name="Tâche récurrente"
    )
    
    recurrence_type = models.CharField(
        max_length=20,
        choices=[
            ('quotidien', 'Quotidien'),
            ('hebdomadaire', 'Hebdomadaire'),
            ('mensuel', 'Mensuel'),
        ],
        blank=True,
        verbose_name="Type de récurrence"
    )
    
    recurrence_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fin de récurrence"
    )
    
    # Résultats
    commentaire = models.TextField(
        verbose_name="Commentaire de l'employé",
        blank=True
    )
    
    temps_passe = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Temps passé (minutes)"
    )
    
    class Meta:
        verbose_name = "Tâche"
        verbose_name_plural = "Tâches"
        ordering = ['-date_prevue']
        indexes = [
            models.Index(fields=['statut']),
            models.Index(fields=['date_prevue']),
            models.Index(fields=['priorite']),
            models.Index(fields=['type_tache']),
        ]
    
    def __str__(self):
        return f"{self.titre} - {self.assigne_a.get_full_name()}"
    
    @property
    def is_overdue(self):
        """Vérifie si la tâche est en retard"""
        from django.utils import timezone
        return (
            self.statut in ['planifie', 'en_cours'] and 
            self.date_prevue < timezone.now()
        )
    
    @property
    def duree_reelle(self):
        """Calcule la durée réelle de la tâche"""
        if self.date_debut and self.date_fin:
            delta = self.date_fin - self.date_debut
            return int(delta.total_seconds() / 60)  # en minutes
        return self.temps_passe
    
    def start_task(self):
        """Démarre la tâche"""
        from django.utils import timezone
        
        self.statut = 'en_cours'
        self.date_debut = timezone.now()
        self.save()
    
    def complete_task(self, commentaire="", temps_passe=None):
        """Marque la tâche comme terminée"""
        from django.utils import timezone
        
        self.statut = 'complete'
        self.date_fin = timezone.now()
        if commentaire:
            self.commentaire = commentaire
        if temps_passe:
            self.temps_passe = temps_passe
        self.save()
        
        # Générer la prochaine occurrence si récurrente
        if self.is_recurrente:
            self.generate_next_occurrence()
    
    def generate_next_occurrence(self):
        """Génère la prochaine occurrence pour les tâches récurrentes"""
        from datetime import timedelta
        
        if not self.is_recurrente or not self.recurrence_type:
            return
        
        # Calculer la prochaine date
        if self.recurrence_type == 'quotidien':
            next_date = self.date_prevue + timedelta(days=1)
        elif self.recurrence_type == 'hebdomadaire':
            next_date = self.date_prevue + timedelta(weeks=1)
        elif self.recurrence_type == 'mensuel':
            next_date = self.date_prevue + timedelta(days=30)
        else:
            return
        
        # Vérifier si on n'a pas dépassé la date de fin
        if self.recurrence_fin and next_date.date() > self.recurrence_fin:
            return
        
        # Créer la nouvelle tâche
        Task.objects.create(
            titre=self.titre,
            description=self.description,
            type_tache=self.type_tache,
            bien=self.bien,
            assigne_a=self.assigne_a,
            cree_par=self.cree_par,
            date_prevue=next_date,
            duree_estimee=self.duree_estimee,
            priorite=self.priorite,
            is_recurrente=self.is_recurrente,
            recurrence_type=self.recurrence_type,
            recurrence_fin=self.recurrence_fin,
        )


class TaskMedia(BaseModel):
    """Modèle pour les médias associés aux tâches"""
    
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='medias',
        verbose_name="Tâche"
    )
    
    type_media = models.CharField(
        max_length=20,
        choices=[
            ('photo_avant', 'Photo avant'),
            ('photo_apres', 'Photo après'),
            ('rapport', 'Rapport'),
            ('facture', 'Facture'),
            ('autre', 'Autre'),
        ],
        verbose_name="Type de média"
    )
    
    fichier = models.FileField(
        upload_to='tasks/media/',
        verbose_name="Fichier"
    )
    
    description = models.CharField(
        max_length=200,
        verbose_name="Description",
        blank=True
    )
    
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Téléchargé par"
    )
    
    class Meta:
        verbose_name = "Média de tâche"
        verbose_name_plural = "Médias de tâche"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.task.titre} - {self.type_media}"


class WorkSchedule(BaseModel):
    """Modèle pour les horaires de travail des employés"""
    
    employee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='horaires_travail',
        verbose_name="Employé",
        limit_choices_to={'user_type__in': ['agent_terrain', 'technicien']}
    )
    
    jour_semaine = models.CharField(
        max_length=10,
        choices=[
            ('lundi', 'Lundi'),
            ('mardi', 'Mardi'),
            ('mercredi', 'Mercredi'),
            ('jeudi', 'Jeudi'),
            ('vendredi', 'Vendredi'),
            ('samedi', 'Samedi'),
            ('dimanche', 'Dimanche'),
        ],
        verbose_name="Jour de la semaine"
    )
    
    heure_debut = models.TimeField(
        verbose_name="Heure de début"
    )
    
    heure_fin = models.TimeField(
        verbose_name="Heure de fin"
    )
    
    is_working_day = models.BooleanField(
        default=True,
        verbose_name="Jour travaillé"
    )
    
    class Meta:
        verbose_name = "Horaire de travail"
        verbose_name_plural = "Horaires de travail"
        unique_together = [['employee', 'jour_semaine']]
        ordering = ['employee', 'jour_semaine']
    
    def __str__(self):
        if self.is_working_day:
            return f"{self.employee.get_full_name()} - {self.jour_semaine}: {self.heure_debut}-{self.heure_fin}"
        else:
            return f"{self.employee.get_full_name()} - {self.jour_semaine}: Repos"


class Absence(BaseModel):
    """Modèle pour les absences des employés"""
    
    employee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='absences',
        verbose_name="Employé",
        limit_choices_to={'user_type__in': ['agent_terrain', 'technicien']}
    )
    
    type_absence = models.CharField(
        max_length=20,
        choices=[
            ('conge_paye', 'Congé payé'),
            ('conge_sans_solde', 'Congé sans solde'),
            ('maladie', 'Maladie'),
            ('formation', 'Formation'),
            ('personnel', 'Personnel'),
        ],
        verbose_name="Type d'absence"
    )
    
    date_debut = models.DateField(
        verbose_name="Date de début"
    )
    
    date_fin = models.DateField(
        verbose_name="Date de fin"
    )
    
    motif = models.TextField(
        verbose_name="Motif",
        blank=True
    )
    
    statut = models.CharField(
        max_length=15,
        choices=[
            ('demande', 'Demandé'),
            ('approuve', 'Approuvé'),
            ('refuse', 'Refusé'),
        ],
        default='demande',
        verbose_name="Statut"
    )
    
    approuve_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='absences_approuvees',
        verbose_name="Approuvé par"
    )
    
    date_approbation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date d'approbation"
    )
    
    class Meta:
        verbose_name = "Absence"
        verbose_name_plural = "Absences"
        ordering = ['-date_debut']
        indexes = [
            models.Index(fields=['date_debut', 'date_fin']),
            models.Index(fields=['statut']),
        ]
    
    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.type_absence} ({self.date_debut} au {self.date_fin})"
    
    @property
    def duration_days(self):
        """Nombre de jours d'absence"""
        return (self.date_fin - self.date_debut).days + 1
    
    def approve(self, approved_by):
        """Approuve l'absence"""
        from django.utils import timezone
        
        self.statut = 'approuve'
        self.approuve_par = approved_by
        self.date_approbation = timezone.now()
        self.save()
    
    def reject(self):
        """Rejette l'absence"""
        self.statut = 'refuse'
        self.save()