# apps/payments/forms.py
from django import forms
from .models import Payment

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = [
            'facture', 'montant', 'date_paiement', 'moyen_paiement', 
            'reference_transaction', 'commentaire'
        ]
        widgets = {
            'facture': forms.Select(attrs={'class': 'form-control'}),
            'montant': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'date_paiement': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'moyen_paiement': forms.Select(attrs={'class': 'form-control'}),
            'reference_transaction': forms.TextInput(attrs={'class': 'form-control'}),
            'commentaire': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }