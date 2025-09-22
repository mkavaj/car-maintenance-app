from django.db import models
from django.contrib.auth.models import User

# Create your models here.


class Car(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cars', null=True, blank=True)
    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    year = models.IntegerField()
    photo = models.ImageField(upload_to='car_photos/', blank=True, null=True)
    mileage = models.IntegerField(default=0)  # Current mileage
    current_tire_type = models.CharField(max_length=10, choices=[('summer', 'Summer'), ('winter', 'Winter'), ('allseason', 'All Season'), ('none', 'None')], default='none')

    def __str__(self):
        return f"{self.make} {self.model} ({self.year})"

class ServiceRecord(models.Model):
    SERVICE_TYPES = [
        ('oil', 'Oil Change'),
        ('tire', 'Tire Change'),
        ('brake', 'Brake Change'),
        ('battery', 'Battery Replacement'),
        ('airfilter', 'Air Filter Change'),
        ('inspection', 'Inspection'),
        ('other', 'Other Service'),
    ]
    TIRE_TYPES = [
        ('summer', 'Summer'),
        ('winter', 'Winter'),
        ('allseason', 'All Season'),
        ('none', 'None'),
    ]
    car = models.ForeignKey(Car, related_name='services', on_delete=models.CASCADE)
    date = models.DateField()
    mileage = models.IntegerField()
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES)
    custom_service_name = models.CharField(max_length=100, blank=True, null=True)
    tire_type = models.CharField(max_length=10, choices=TIRE_TYPES, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        if self.service_type == 'other' and self.custom_service_name:
            return f"{self.custom_service_name} for {self.car} on {self.date}"
        return f"{self.get_service_type_display()} for {self.car} on {self.date}"
