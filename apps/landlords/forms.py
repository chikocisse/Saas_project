# apps/landlords/forms.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Landlord

User = get_user_model()

class LandlordForm(forms.ModelForm):
    # Champs utilisateur
    first_name = forms.CharField(max_length=150, label="Prénom")
    last_name = forms.CharField(max_length=150, label="Nom")
    email = forms.EmailField(label="Email")
    phone = forms.CharField(max_length=20, label="Téléphone")
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False, label="Adresse")
    
    class Meta:
        model = Landlord
        fields = [
            'landlord_type', 'company_name', 'siret_number', 'commission_rate'
        ]
        widgets = {
            'landlord_type': forms.Select(attrs={'class': 'form-control'}),
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'siret_number': forms.TextInput(attrs={'class': 'form-control'}),
            'commission_rate': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '100', 'step': '0.01'}),
        }
    
    def save(self, commit=True):
        # Créer d'abord l'utilisateur
        user = User.objects.create_user(
            username=f"landlord_{User.objects.count() + 1:03d}",
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            user_type='bailleur',
            phone=self.cleaned_data['phone'],
            address=self.cleaned_data.get('address', '')
        )
        
        # Créer le profil bailleur
        landlord = super().save(commit=False)
        landlord.user = user
        landlord.tax_address = self.cleaned_data.get('address', '')
        if commit:
            landlord.save()
        return landlord