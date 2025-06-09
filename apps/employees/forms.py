# apps/employees/forms.py
from django import forms
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from .models import Task, Employee
from apps.properties.models import Property
from apps.maintenance.models import Intervention, InterventionMedia
from datetime import datetime

User = get_user_model()

class EmployeeForm(forms.ModelForm):
    # Champs utilisateur
    first_name = forms.CharField(max_length=150, label="Prénom")
    last_name = forms.CharField(max_length=150, label="Nom")
    email = forms.EmailField(label="Email")
    phone = forms.CharField(max_length=20, label="Téléphone")
    user_type = forms.ChoiceField(
        choices=[('agent_terrain', 'Agent de terrain'), ('technicien', 'Technicien')],
        label="Type d'employé"
    )
    
    class Meta:
        model = Employee
        fields = ['specialite', 'date_embauche', 'salaire']
        widgets = {
            'specialite': forms.Select(attrs={'class': 'form-control'}),
            'date_embauche': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'salaire': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
        }
    
    def save(self, commit=True):
        # Créer d'abord l'utilisateur
        user = User.objects.create_user(
            username=f"{self.cleaned_data['user_type']}_{User.objects.count() + 1:03d}",
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            user_type=self.cleaned_data['user_type'],
            phone=self.cleaned_data['phone']
        )
        
        # Créer le profil employé
        employee = super().save(commit=False)
        employee.user = user
        if commit:
            employee.save()
        return employee



class TaskForm(forms.ModelForm):
    """Formulaire pour créer/modifier une tâche"""
    
    class Meta:
        model = Task
        fields = [
            'titre', 'description', 'type_tache', 'priorite', 
            'bien', 'assigne_a', 'date_prevue', 'duree_estimee',
            'is_recurrente', 'recurrence_type', 'recurrence_fin'
        ]
        widgets = {
            'titre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de la tâche'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description détaillée de la tâche...'
            }),
            'type_tache': forms.Select(attrs={'class': 'form-select'}),
            'priorite': forms.Select(attrs={'class': 'form-select'}),
            'bien': forms.Select(attrs={'class': 'form-select'}),
            'assigne_a': forms.Select(attrs={'class': 'form-select'}),
            'date_prevue': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'duree_estimee': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Durée en minutes',
                'min': '1'
            }),
            'is_recurrente': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'recurrence_type': forms.Select(attrs={'class': 'form-select'}),
            'recurrence_fin': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrer les employés par type
        self.fields['assigne_a'].queryset = User.objects.filter(
            user_type__in=['agent_terrain', 'technicien'],
            is_active=True
        )
        
        # Rendre certains champs optionnels
        self.fields['bien'].required = False
        self.fields['duree_estimee'].required = False
        self.fields['recurrence_type'].required = False
        self.fields['recurrence_fin'].required = False
        
        # Labels en français
        self.fields['titre'].label = 'Titre'
        self.fields['description'].label = 'Description'
        self.fields['type_tache'].label = 'Type de tâche'
        self.fields['priorite'].label = 'Priorité'
        self.fields['bien'].label = 'Bien concerné (optionnel)'
        self.fields['assigne_a'].label = 'Assigné à'
        self.fields['date_prevue'].label = 'Date prévue'
        self.fields['duree_estimee'].label = 'Durée estimée (minutes)'
        self.fields['is_recurrente'].label = 'Tâche récurrente'
        self.fields['recurrence_type'].label = 'Type de récurrence'
        self.fields['recurrence_fin'].label = 'Fin de récurrence'


class TaskCompletionForm(forms.Form):
    """Formulaire pour terminer une tâche depuis mobile"""
    
    commentaire = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Décrivez le travail effectué, les éventuels problèmes rencontrés...'
        }),
        label='Rapport de tâche',
        required=False,
        help_text='Décrivez le travail réalisé'
    )
    
    temps_passe = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Temps en minutes',
            'min': '1'
        }),
        label='Temps passé (minutes)',
        required=False,
        validators=[MinValueValidator(1)]
    )
    
    materiel_utilise = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Liste du matériel/produits utilisés'
        }),
        label='Matériel utilisé',
        required=False
    )
    
    def clean_temps_passe(self):
        temps = self.cleaned_data.get('temps_passe')
        if temps and temps > 1440:  # Plus de 24h
            raise forms.ValidationError('Le temps ne peut pas dépasser 24 heures')
        return temps


class InterventionReportForm(forms.Form):
    """Formulaire pour ajouter un rapport technique à une intervention"""
    
    commentaire_technicien = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': 'Décrivez en détail les travaux effectués, les problèmes identifiés, les solutions apportées...'
        }),
        label='Rapport technique',
        help_text='Ce rapport sera visible par le manager et le locataire'
    )
    
    cout_reel = forms.DecimalField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Coût en FCFA',
            'step': '0.01'
        }),
        label='Coût réel (FCFA)',
        required=False,
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    pieces_utilisees = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Liste des pièces détachées, matériaux, produits utilisés...'
        }),
        label='Pièces/Matériaux utilisés',
        required=False
    )
    
    recommandations = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Recommandations pour éviter la récurrence du problème...'
        }),
        label='Recommandations',
        required=False
    )


class InterventionMediaForm(forms.ModelForm):
    """Formulaire pour uploader des médias d'intervention"""
    
    class Meta:
        model = InterventionMedia
        fields = ['type_media', 'fichier', 'description']
        widgets = {
            'type_media': forms.Select(attrs={'class': 'form-select'}),
            'fichier': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,application/pdf'
            }),
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Description du média (optionnel)'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].required = False
        
        # Labels en français
        self.fields['type_media'].label = 'Type de média'
        self.fields['fichier'].label = 'Fichier'
        self.fields['description'].label = 'Description'


class EmployeeAvailabilityForm(forms.Form):
    """Formulaire pour mettre à jour la disponibilité d'un employé"""
    
    is_available = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='Disponible',
        required=False
    )
    
    raison_indisponibilite = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Raison de l\'indisponibilité'
        }),
        label='Raison de l\'indisponibilité',
        required=False
    )
    
    date_retour_disponibilite = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='Date de retour prévue',
        required=False
    )
    
    def clean(self):
        cleaned_data = super().clean()
        is_available = cleaned_data.get('is_available')
        raison = cleaned_data.get('raison_indisponibilite')
        date_retour = cleaned_data.get('date_retour_disponibilite')
        
        if not is_available and not raison:
            raise forms.ValidationError(
                'Veuillez indiquer la raison de l\'indisponibilité'
            )
        
        if not is_available and date_retour and date_retour <= datetime.now().date():
            raise forms.ValidationError(
                'La date de retour doit être dans le futur'
            )
        
        return cleaned_data


class QuickTaskForm(forms.Form):
    """Formulaire simplifié pour création rapide de tâche depuis mobile"""
    
    titre = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Titre de la tâche'
        }),
        label='Titre',
        max_length=200
    )
    
    type_tache = forms.ChoiceField(
        choices=Task.TYPE_TACHE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Type de tâche'
    )
    
    priorite = forms.ChoiceField(
        choices=Task.PRIORITE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Priorité',
        initial='normale'
    )
    
    assigne_a = forms.ModelChoiceField(
        queryset=User.objects.filter(
            user_type__in=['agent_terrain', 'technicien'],
            is_active=True
        ),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Assigné à'
    )
    
    date_prevue = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='Date prévue'
    )
    
    description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Description courte (optionnel)'
        }),
        label='Description',
        required=False
    )


class FilterTasksForm(forms.Form):
    """Formulaire pour filtrer les tâches sur mobile"""
    
    status = forms.ChoiceField(
        choices=[('', 'Tous les statuts')] + Task.STATUT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
        required=False,
        label='Statut'
    )
    
    priority = forms.ChoiceField(
        choices=[('', 'Toutes les priorités')] + Task.PRIORITE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
        required=False,
        label='Priorité'
    )
    
    type_tache = forms.ChoiceField(
        choices=[('', 'Tous les types')] + Task.TYPE_TACHE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
        required=False,
        label='Type'
    )
    
    period = forms.ChoiceField(
        choices=[
            ('', 'Toutes les périodes'),
            ('today', 'Aujourd\'hui'),
            ('week', 'Cette semaine'),
            ('month', 'Ce mois'),
            ('overdue', 'En retard')
        ],
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
        required=False,
        label='Période'
    )
    
    employee = forms.ModelChoiceField(
        queryset=User.objects.filter(
            user_type__in=['agent_terrain', 'technicien'],
            is_active=True
        ),
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
        required=False,
        label='Employé',
        empty_label='Tous les employés'
    )


class LocationUpdateForm(forms.Form):
    """Formulaire pour mettre à jour la géolocalisation mobile"""
    
    latitude = forms.FloatField(
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90)
        ]
    )
    
    longitude = forms.FloatField(
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180)
        ]
    )
    
    accuracy = forms.FloatField(
        required=False,
        validators=[MinValueValidator(0)]
    )
    
    timestamp = forms.DateTimeField(
        required=False
    )
    
    def clean_timestamp(self):
        timestamp = self.cleaned_data.get('timestamp')
        if not timestamp:
            timestamp = datetime.now()
        return timestamp


class PhotoUploadForm(forms.Form):
    """Formulaire pour upload de photos depuis mobile"""
    
    PHOTO_TYPE_CHOICES = [
        ('photo_avant', 'Photo avant'),
        ('photo_apres', 'Photo après'),
        ('photo_probleme', 'Photo du problème'),
        ('photo_solution', 'Photo de la solution'),
        ('autre', 'Autre')
    ]
    
    photo = forms.ImageField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*',
            'capture': 'environment'
        }),
        label='Photo'
    )
    
    type_photo = forms.ChoiceField(
        choices=PHOTO_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Type de photo',
        initial='photo_apres'
    )
    
    description = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Description de la photo (optionnel)'
        }),
        label='Description',
        required=False,
        max_length=200
    )
    
    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        
        if photo:
            # Vérifier la taille (max 10MB)
            if photo.size > 10 * 1024 * 1024:
                raise forms.ValidationError('La photo ne peut pas dépasser 10MB')
            
            # Vérifier le type de fichier
            if not photo.content_type.startswith('image/'):
                raise forms.ValidationError('Le fichier doit être une image')
        
        return photo


class VoiceNoteForm(forms.Form):
    """Formulaire pour les notes vocales"""
    
    audio_file = forms.FileField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'audio/*'
        }),
        label='Fichier audio'
    )
    
    duration = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label='Durée (secondes)',
        validators=[MinValueValidator(1), MaxValueValidator(300)]  # Max 5 min
    )
    
    transcription = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Transcription automatique (si disponible)'
        }),
        label='Transcription',
        required=False
    )
    
    def clean_audio_file(self):
        audio = self.cleaned_data.get('audio_file')
        
        if audio:
            # Vérifier la taille (max 25MB)
            if audio.size > 25 * 1024 * 1024:
                raise forms.ValidationError('Le fichier audio ne peut pas dépasser 25MB')
            
            # Vérifier le type de fichier
            allowed_types = ['audio/mpeg', 'audio/wav', 'audio/ogg', 'audio/mp4', 'audio/webm']
            if audio.content_type not in allowed_types:
                raise forms.ValidationError('Format audio non supporté')
        
        return audio


class TimeTrackingForm(forms.Form):
    """Formulaire pour le suivi du temps de travail"""
    
    start_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='Heure de début'
    )
    
    end_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='Heure de fin',
        required=False
    )
    
    break_duration = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Durée des pauses en minutes'
        }),
        label='Durée des pauses (minutes)',
        required=False,
        validators=[MinValueValidator(0)]
    )
    
    activity_description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Description de l\'activité'
        }),
        label='Description de l\'activité',
        required=False
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        
        if start_time and end_time:
            if end_time <= start_time:
                raise forms.ValidationError(
                    'L\'heure de fin doit être postérieure à l\'heure de début'
                )
            
            # Vérifier que la durée n'est pas excessive (max 24h)
            duration = end_time - start_time
            if duration.total_seconds() > 24 * 3600:
                raise forms.ValidationError(
                    'La durée de travail ne peut pas dépasser 24 heures'
                )
        
        return cleaned_data


class EmployeeProfileUpdateForm(forms.ModelForm):
    """Formulaire pour mettre à jour le profil employé depuis mobile"""
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Prénom'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+221 XX XXX XX XX'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@example.com'
            }),
        }
    
    # Champs supplémentaires pour le profil employé
    specialite = forms.ChoiceField(
        choices=Employee.SPECIALITES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Spécialité',
        required=False
    )
    
    telephone_professionnel = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Téléphone professionnel'
        }),
        label='Téléphone professionnel',
        required=False
    )
    
    def __init__(self, *args, **kwargs):
        self.employee_instance = kwargs.pop('employee_instance', None)
        super().__init__(*args, **kwargs)
        
        if self.employee_instance:
            self.fields['specialite'].initial = self.employee_instance.specialite
            self.fields['telephone_professionnel'].initial = self.employee_instance.telephone_professionnel
    
    def save(self, commit=True):
        user = super().save(commit=commit)
        
        if self.employee_instance and commit:
            # Mettre à jour les champs du profil employé
            self.employee_instance.specialite = self.cleaned_data.get('specialite')
            self.employee_instance.telephone_professionnel = self.cleaned_data.get('telephone_professionnel')
            self.employee_instance.save()
        
        return user


class FeedbackForm(forms.Form):
    """Formulaire pour les retours utilisateurs depuis mobile"""
    
    FEEDBACK_TYPES = [
        ('bug', 'Signaler un bug'),
        ('suggestion', 'Suggestion d\'amélioration'),
        ('feature', 'Demande de fonctionnalité'),
        ('compliment', 'Compliment'),
        ('other', 'Autre')
    ]
    
    SATISFACTION_CHOICES = [
        (1, 'Très insatisfait'),
        (2, 'Insatisfait'),
        (3, 'Neutre'),
        (4, 'Satisfait'),
        (5, 'Très satisfait')
    ]
    
    type_feedback = forms.ChoiceField(
        choices=FEEDBACK_TYPES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Type de retour'
    )
    
    satisfaction = forms.ChoiceField(
        choices=SATISFACTION_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='Satisfaction générale',
        required=False
    )
    
    sujet = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Sujet de votre retour'
        }),
        label='Sujet',
        max_length=200
    )
    
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': 'Décrivez votre retour en détail...'
        }),
        label='Message'
    )
    
    page_concernee = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Page concernée',
        required=False
    )
    
    screenshot = forms.ImageField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        }),
        label='Capture d\'écran (optionnel)',
        required=False
    )
    
    def clean_screenshot(self):
        screenshot = self.cleaned_data.get('screenshot')
        
        if screenshot:
            # Vérifier la taille (max 5MB)
            if screenshot.size > 5 * 1024 * 1024:
                raise forms.ValidationError('La capture d\'écran ne peut pas dépasser 5MB')
        
        return screenshot


class OfflineSyncForm(forms.Form):
    """Formulaire pour synchroniser les données hors ligne"""
    
    sync_data = forms.CharField(
        widget=forms.Textarea,
        label='Données à synchroniser'
    )
    
    last_sync = forms.DateTimeField(
        required=False,
        label='Dernière synchronisation'
    )
    
    device_info = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Informations de l\'appareil',
        required=False
    )
    
    def clean_sync_data(self):
        import json
        sync_data = self.cleaned_data.get('sync_data')
        
        try:
            # Valider que c'est du JSON valide
            data = json.loads(sync_data)
            
            # Vérifier la structure des données
            if not isinstance(data, dict):
                raise forms.ValidationError('Format de données invalide')
            
            # Vérifier les clés requises
            required_keys = ['tasks', 'timestamp', 'device_id']
            for key in required_keys:
                if key not in data:
                    raise forms.ValidationError(f'Clé manquante: {key}')
            
            return sync_data
            
        except json.JSONDecodeError:
            raise forms.ValidationError('Données JSON invalides')


# ===== Widgets personnalisés pour mobile =====

class MobileFileWidget(forms.FileInput):
    """Widget personnalisé pour l'upload de fichiers sur mobile"""
    
    def __init__(self, attrs=None, capture_type='environment'):
        default_attrs = {
            'class': 'form-control',
            'capture': capture_type
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)


class MobileSelectWidget(forms.Select):
    """Widget select optimisé pour mobile"""
    
    def __init__(self, attrs=None):
        default_attrs = {
            'class': 'form-select form-select-lg',
            'style': 'font-size: 16px;'  # Évite le zoom sur iOS
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)


class MobileTextInput(forms.TextInput):
    """Widget input optimisé pour mobile"""
    
    def __init__(self, attrs=None):
        default_attrs = {
            'class': 'form-control form-control-lg',
            'style': 'font-size: 16px;'  # Évite le zoom sur iOS
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)


class MobileTextarea(forms.Textarea):
    """Widget textarea optimisé pour mobile"""
    
    def __init__(self, attrs=None):
        default_attrs = {
            'class': 'form-control',
            'style': 'font-size: 16px; resize: none;',
            'rows': 4
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)