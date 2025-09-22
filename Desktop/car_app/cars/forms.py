from django import forms
from .models import Car, ServiceRecord

class CarForm(forms.ModelForm):
    class Meta:
        model = Car
        fields = ['make', 'model', 'year', 'photo', 'mileage', 'current_tire_type']
        widgets = {
            'current_tire_type': forms.Select(choices=[('summer', 'Summer'), ('winter', 'Winter'), ('allseason', 'All Season'), ('none', 'None')]),
        }

class ServiceRecordForm(forms.ModelForm):
    class Meta:
        model = ServiceRecord
        fields = ['date', 'mileage', 'service_type', 'custom_service_name', 'tire_type', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }
