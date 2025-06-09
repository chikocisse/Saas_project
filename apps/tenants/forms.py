# apps/tenants/forms.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Tenant

User = get_user_model()

class TenantForm(forms.ModelForm):
    # Champs utilisateur
    first_name = forms.CharField(max_length=150, label="Prénom")
    last_name = forms.CharField(max_length=150, label="Nom")
    email = forms.EmailField(label="Email")
    phone = forms.CharField(max_length=20, label="Téléphone")
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False, label="Adresse")
    
    class Meta:
        model = Tenant
        fields = [
            'date_entree', 'piece_identite', 'situation_professionnelle', 
            'revenus_mensuels', 'garant_nom', 'garant_telephone'
        ]
        widgets = {
            'date_entree': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'piece_identite': forms.TextInput(attrs={'class': 'form-control'}),
            'situation_professionnelle': forms.TextInput(attrs={'class': 'form-control'}),
            'revenus_mensuels': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'garant_nom': forms.TextInput(attrs={'class': 'form-control'}),
            'garant_telephone': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def save(self, commit=True):
        # Créer d'abord l'utilisateur
        user = User.objects.create_user(
            username=f"tenant_{User.objects.count() + 1:03d}",
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            user_type='locataire',
            phone=self.cleaned_data['phone'],
            address=self.cleaned_data.get('address', '')
        )
        
        # Créer le profil locataire
        tenant = super().save(commit=False)
        tenant.user = user
        if commit:
            tenant.save()
        return tenant