from django.db import models
from apps.core.models import BaseModel
from apps.core.utils import generate_reference


class RentalContract(BaseModel):
    contract_number = models.CharField(max_length=20, unique=True)
    
    property = models.ForeignKey(
        'properties.Property', 
        on_delete=models.CASCADE, 
        related_name='contracts'
    )
    
    tenant = models.ForeignKey(
        'tenants.Tenant', 
        on_delete=models.CASCADE, 
        related_name='contracts'
    )
    
    start_date = models.DateField()
    end_date = models.DateField()
    monthly_rent = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='draft')

    class Meta:
        verbose_name = "Contrat de location"
        verbose_name_plural = "Contrats de location"

    def save(self, *args, **kwargs):
        if not self.contract_number:
            self.contract_number = generate_reference('CTR')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.contract_number