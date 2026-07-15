import uuid
from django.db import models
from photos.models import Photo

# Create your models here.
class Verification(models.Model):
    photo = models.OneToOneField(Photo, on_delete=models.CASCADE, primary_key=True, related_name='verification_data')
    verification_code = models.CharField(max_length=100)
    signature = models.CharField(max_length=100)
    location = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    metadata = models.JSONField(null=True, blank=True)  



