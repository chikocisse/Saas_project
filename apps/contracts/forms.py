from django import forms
from django.contrib.admin.widgets import AdminDateWidget
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Row, Column, Submit, HTML
from crispy_forms.bootstrap import FormActions
from .models import RentalContract


class RentalContractForm(forms.ModelForm):
    """
    Formulaire pour créer/modifier un contrat de location
    """
    
    class Meta:
        model = RentalContract
        fields = [
            'contract_number',
            'property', 
            'tenant',
            'start_date',
            'end_date', 
            'monthly_rent',
            'status'
        ]
        
        widgets = {
            'start_date': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
            'end_date': forms.DateInput(
                attrs={
                    'type': 'date', 
                    'class': 'form-control'
                }
            ),
            'monthly_rent': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'contract_number': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'readonly': True,
                    'placeholder': 'Généré automatiquement'
                }
            ),
            'property': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'tenant': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'status': forms.Select(
                attrs={'class': 'form-control'}
            ),
        }
        
        labels = {
            'contract_number': 'Numéro de contrat',
            'property': 'Bien immobilier',
            'tenant': 'Locataire',
            'start_date': 'Date de début',
            'end_date': 'Date de fin',
            'monthly_rent': 'Loyer mensuel (FCFA)',
            'status': 'Statut',
        }
        
        help_texts = {
            'contract_number': 'Le numéro sera généré automatiquement si laissé vide',
            'monthly_rent': 'Montant du loyer mensuel en francs CFA',
            'start_date': 'Date de début du contrat',
            'end_date': 'Date de fin du contrat',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configuration Crispy Forms
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_class = 'needs-validation'
        self.helper.attrs = {'novalidate': True}
        
        # Masquer le champ contract_number pour la création
        if not self.instance.pk:
            self.fields['contract_number'].widget = forms.HiddenInput()
        
        # Layout du formulaire
        self.helper.layout = Layout(
            Fieldset(
                'Informations générales',
                Row(
                    Column('contract_number', css_class='form-group col-md-6'),
                    Column('status', css_class='form-group col-md-6'),
                    css_class='form-row'
                ),
                Row(
                    Column('property', css_class='form-group col-md-6'),
                    Column('tenant', css_class='form-group col-md-6'),
                    css_class='form-row'
                ),
            ),
            Fieldset(
                'Période et conditions',
                Row(
                    Column('start_date', css_class='form-group col-md-6'),
                    Column('end_date', css_class='form-group col-md-6'),
                    css_class='form-row'
                ),
                Row(
                    Column('monthly_rent', css_class='form-group col-md-6'),
                    css_class='form-row'
                ),
            ),
            FormActions(
                Submit('save', 'Enregistrer le contrat', css_class='btn btn-primary'),
                HTML('<a href="{% url "contracts:list" %}" class="btn btn-secondary ml-2">Annuler</a>')
            )
        )

    def clean(self):
        """
        Validation personnalisée du formulaire
        """
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        # Vérifier que la date de fin est après la date de début
        if start_date and end_date:
            if end_date <= start_date:
                raise forms.ValidationError(
                    "La date de fin doit être postérieure à la date de début."
                )
        
        return cleaned_data

    def clean_monthly_rent(self):
        """
        Validation du loyer mensuel
        """
        monthly_rent = self.cleaned_data.get('monthly_rent')
        
        if monthly_rent is not None and monthly_rent <= 0:
            raise forms.ValidationError(
                "Le loyer mensuel doit être supérieur à 0."
            )
        
        return monthly_rent


class ContractFilterForm(forms.Form):
    """
    Formulaire de filtres pour la liste des contrats
    """
    
    STATUS_CHOICES = [
        ('', 'Tous les statuts'),
        ('draft', 'Brouillon'),
        ('active', 'Actif'),
        ('expired', 'Expiré'),
        ('terminated', 'Résilié'),
    ]
    
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Rechercher par numéro, bien ou locataire...',
            'class': 'form-control'
        }),
        label='Recherche'
    )
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Statut'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'get'
        self.helper.form_class = 'form-inline'
        self.helper.field_template = 'bootstrap4/layout/inline_field.html'
        
        self.helper.layout = Layout(
            Row(
                Column('search', css_class='form-group col-md-6'),
                Column('status', css_class='form-group col-md-4'),
                Column(
                    Submit('filter', 'Filtrer', css_class='btn btn-primary'),
                    css_class='form-group col-md-2'
                ),
                css_class='form-row'
            )
        )


class ContractQuickCreateForm(forms.ModelForm):
    """
    Formulaire simplifié pour création rapide de contrat
    """
    
    class Meta:
        model = RentalContract
        fields = ['property', 'tenant', 'start_date', 'monthly_rent']
        
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'monthly_rent': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }
        
        labels = {
            'property': 'Bien',
            'tenant': 'Locataire', 
            'start_date': 'Date de début',
            'monthly_rent': 'Loyer mensuel',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_tag = False  # Pas de balise form (pour modal)
        
        self.helper.layout = Layout(
            'property',
            'tenant',
            'start_date',
            'monthly_rent',
        )

    def save(self, commit=True):
        """
        Sauvegarde avec valeurs par défaut
        """
        contract = super().save(commit=False)
        
        # Définir des valeurs par défaut
        if not contract.end_date:
            # Contrat d'1 an par défaut
            from datetime import timedelta
            contract.end_date = contract.start_date + timedelta(days=365)
        
        if not contract.status:
            contract.status = 'active'
        
        if commit:
            contract.save()
        
        return contract