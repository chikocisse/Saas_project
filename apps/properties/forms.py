# apps/properties/forms.py
from django import forms
from .models import Property

class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = [
            'name', 'property_type', 'address', 'neighborhood', 'city', 
            'base_rent', 'charges', 'surface_area', 'rooms_count', 
            'bedrooms_count', 'is_furnished', 'landlord'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom du bien'}),
            'property_type': forms.Select(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'neighborhood': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'base_rent': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'charges': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'surface_area': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'rooms_count': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'bedrooms_count': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'is_furnished': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'landlord': forms.Select(attrs={'class': 'form-control'}),
        }
