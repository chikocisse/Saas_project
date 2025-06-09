# apps/maintenance/forms.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Intervention
from apps.properties.models import Property
from apps.tenants.models import Tenant

User = get_user_model()


class InterventionForm(forms.ModelForm):
    """Formulaire pour créer/modifier une intervention"""
    
    class Meta:
        model = Intervention
        fields = [
            'titre', 'description', 'type_intervention', 'priorite',
            'bien', 'locataire', 'technicien', 'cout_estime'
        ]
        
        widgets = {
            'titre': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Ex: Réparation fuite d\'eau salle de bain'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 4,
                'placeholder': 'Décrivez en détail le problème, les symptômes observés, l\'urgence de la situation...'
            }),
            'type_intervention': forms.Select(attrs={
                'class': 'form-select'
            }),
            'priorite': forms.Select(attrs={
                'class': 'form-select'
            }),
            'bien': forms.Select(attrs={
                'class': 'form-select'
            }),
            'locataire': forms.Select(attrs={
                'class': 'form-select'
            }),
            'technicien': forms.Select(attrs={
                'class': 'form-select'
            }),
            'cout_estime': forms.NumberInput(attrs={
                'class': 'form-input',
                'step': '0.01',
                'min': '0',
                'placeholder': 'Ex: 25000'
            }),
        }
        
        labels = {
            'titre': 'Titre de l\'intervention',
            'description': 'Description du problème',
            'type_intervention': 'Type d\'intervention',
            'priorite': 'Priorité',
            'bien': 'Bien concerné',
            'locataire': 'Locataire concerné',
            'technicien': 'Technicien assigné',
            'cout_estime': 'Coût estimé (FCFA)',
        }
        
        help_texts = {
            'titre': 'Décrivez brièvement le problème ou l\'intervention',
            'description': 'Détaillez le problème, les symptômes observés, l\'urgence',
            'bien': 'Sélectionnez le bien concerné par l\'intervention',
            'locataire': 'Locataire ayant signalé le problème (optionnel)',
            'technicien': 'Technicien à assigner (peut être fait plus tard)',
            'cout_estime': 'Estimation approximative du coût en FCFA',
            'priorite': 'Niveau d\'urgence de l\'intervention',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurer les querysets et options
        self.fields['bien'].queryset = Property.objects.all().order_by('name')
        self.fields['locataire'].queryset = Tenant.objects.filter(
            statut='actif'
        ).select_related('user').order_by('user__first_name', 'user__last_name')
        self.fields['technicien'].queryset = User.objects.filter(
            user_type='technicien',
            is_active=True
        ).order_by('first_name', 'last_name')
        
        # Ajouter des choix vides
        self.fields['locataire'].empty_label = "-- Signalement interne --"
        self.fields['technicien'].empty_label = "-- À assigner plus tard --"
        self.fields['bien'].empty_label = "-- Sélectionner un bien --"
        
        # Marquer les champs obligatoires
        self.fields['titre'].required = True
        self.fields['description'].required = True
        self.fields['type_intervention'].required = True
        self.fields['bien'].required = True
        
        # Personnaliser l'affichage des options
        self.fields['bien'].label_from_instance = self._get_property_label
        self.fields['locataire'].label_from_instance = self._get_tenant_label
        self.fields['technicien'].label_from_instance = self._get_technician_label
        
        # Valeurs par défaut
        if not self.instance.pk:  # Nouveau formulaire
            self.fields['priorite'].initial = 'normale'
    
    def _get_property_label(self, obj):
        """Personnalise l'affichage des biens dans le select"""
        return f"{obj.name} - {obj.neighborhood}, {obj.city}"
    
    def _get_tenant_label(self, obj):
        """Personnalise l'affichage des locataires dans le select"""
        return f"{obj.user.get_full_name()} - {obj.piece_identite}"
    
    def _get_technician_label(self, obj):
        """Personnalise l'affichage des techniciens dans le select"""
        # Essayer de récupérer la spécialité depuis le profil employé
        try:
            if hasattr(obj, 'employee_profile'):
                specialite = obj.employee_profile.specialite
                return f"{obj.get_full_name()} ({specialite.title()})"
        except:
            pass
        return f"{obj.get_full_name()} (Technicien)"
    
    def clean(self):
        """Validation personnalisée du formulaire"""
        cleaned_data = super().clean()
        cout_estime = cleaned_data.get('cout_estime')
        priorite = cleaned_data.get('priorite')
        type_intervention = cleaned_data.get('type_intervention')
        
        # Validation du coût estimé
        if cout_estime is not None and cout_estime < 0:
            raise forms.ValidationError(
                "Le coût estimé ne peut pas être négatif."
            )
        
        # Avertissement pour les interventions urgentes sans technicien
        if priorite == 'urgente' and not cleaned_data.get('technicien'):
            # Note: Django ne supporte pas add_warning par défaut, on utilise une validation douce
            pass
        
        # Validation logique du type vs coût estimé
        couts_moyens = {
            'plomberie': 50000,
            'electricite': 75000,
            'climatisation': 100000,
            'peinture': 30000,
            'menage': 10000,
        }
        
        if (cout_estime and type_intervention and 
            type_intervention in couts_moyens and 
            cout_estime > couts_moyens[type_intervention] * 3):
            # Coût très élevé pour ce type d'intervention
            pass  # On pourrait ajouter un avertissement ici
        
        return cleaned_data
    
    def save(self, commit=True):
        """Sauvegarde personnalisée"""
        intervention = super().save(commit=False)
        
        # Définir le statut selon l'assignation
        if not intervention.statut:  # Nouvelle intervention
            if intervention.technicien:
                intervention.statut = 'assigne'
                # La date d'assignation sera définie dans la vue
            else:
                intervention.statut = 'signale'
        
        if commit:
            intervention.save()
        
        return intervention


class InterventionFilterForm(forms.Form):
    """Formulaire pour filtrer les interventions"""
    
    STATUS_CHOICES = [
        ('', 'Tous les statuts'),
    ] + Intervention._meta.get_field('statut').choices
    
    PRIORITY_CHOICES = [
        ('', 'Toutes les priorités'),
    ] + Intervention._meta.get_field('priorite').choices
    
    TYPE_CHOICES = [
        ('', 'Tous les types'),
    ] + Intervention._meta.get_field('type_intervention').choices
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    priority = forms.ChoiceField(
        choices=PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    type_intervention = forms.ChoiceField(
        choices=TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    technician = forms.ModelChoiceField(
        queryset=User.objects.filter(
            user_type='technicien',
            is_active=True
        ).order_by('first_name', 'last_name'),
        required=False,
        empty_label="Tous les techniciens",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    property = forms.ModelChoiceField(
        queryset=Property.objects.all().order_by('name'),
        required=False,
        empty_label="Tous les biens",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Rechercher dans les interventions...'
        })
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-input',
            'type': 'date'
        }),
        label='Date de début'
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-input',
            'type': 'date'
        }),
        label='Date de fin'
    )


class InterventionAssignForm(forms.Form):
    """Formulaire pour assigner une intervention à un technicien"""
    
    technicien = forms.ModelChoiceField(
        queryset=User.objects.filter(
            user_type='technicien',
            is_active=True
        ).order_by('first_name', 'last_name'),
        empty_label="-- Sélectionner un technicien --",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Technicien'
    )
    
    commentaire = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-textarea',
            'rows': 3,
            'placeholder': 'Instructions particulières pour le technicien...'
        }),
        label='Commentaire (optionnel)'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Personnaliser l'affichage des techniciens
        self.fields['technicien'].label_from_instance = self._get_technician_label
    
    def _get_technician_label(self, obj):
        """Personnalise l'affichage des techniciens"""
        try:
            if hasattr(obj, 'employee_profile'):
                specialite = obj.employee_profile.specialite
                return f"{obj.get_full_name()} - {specialite.title()}"
        except:
            pass
        return f"{obj.get_full_name()} - Technicien"


class InterventionCompleteForm(forms.Form):
    """Formulaire pour terminer une intervention"""
    
    commentaire_technicien = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-textarea',
            'rows': 4,
            'placeholder': 'Décrivez les actions effectuées, les pièces utilisées, les recommandations...'
        }),
        label='Rapport d\'intervention',
        help_text='Décrivez en détail ce qui a été fait'
    )
    
    cout_reel = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-input',
            'step': '0.01',
            'placeholder': 'Ex: 35000'
        }),
        label='Coût réel (FCFA)',
        help_text='Coût final de l\'intervention'
    )
    
    satisfaction_locataire = forms.ChoiceField(
        choices=[
            ('', '-- Évaluation --'),
            (1, '1 - Très insatisfait'),
            (2, '2 - Insatisfait'), 
            (3, '3 - Correct'),
            (4, '4 - Satisfait'),
            (5, '5 - Très satisfait'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Satisfaction du locataire',
        help_text='Note donnée par le locataire (si applicable)'
    )
    
    def clean(self):
        cleaned_data = super().clean()
        commentaire = cleaned_data.get('commentaire_technicien')
        
        if not commentaire or len(commentaire.strip()) < 10:
            raise forms.ValidationError(
                "Le rapport d'intervention doit contenir au moins 10 caractères."
            )
        
        return cleaned_data


class InterventionMediaUploadForm(forms.Form):
    """Formulaire pour uploader des médias d'intervention"""
    
    TYPE_CHOICES = [
        ('photo_avant', 'Photo avant intervention'),
        ('photo_apres', 'Photo après intervention'),
        ('facture', 'Facture/Devis'),
        ('rapport', 'Rapport technique'),
        ('autre', 'Autre'),
    ]
    
    fichier = forms.FileField(
        widget=forms.FileInput(attrs={
            'class': 'form-input',
            'accept': 'image/*,.pdf,.doc,.docx'
        }),
        label='Fichier'
    )
    
    type_media = forms.ChoiceField(
        choices=TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Type de fichier'
    )
    
    description = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Description du fichier...'
        }),
        label='Description (optionnel)'
    )
    
    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')
        
        if fichier:
            # Vérifier la taille (max 10MB)
            if fichier.size > 10 * 1024 * 1024:
                raise forms.ValidationError(
                    "La taille du fichier ne doit pas dépasser 10 MB."
                )
            
            # Vérifier le type de fichier
            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.pdf', '.doc', '.docx']
            file_extension = fichier.name.lower().split('.')[-1]
            if f'.{file_extension}' not in allowed_extensions:
                raise forms.ValidationError(
                    "Type de fichier non autorisé. Extensions autorisées : " + 
                    ", ".join(allowed_extensions)
                )
        
        return fichier