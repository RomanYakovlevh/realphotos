import os
import uuid
from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone
import random
import json

# make sure images are saved uniquely
def user_directory_path(instance, filename):
    ext = filename.split('.')[-1]
    # image file will be named: media/uploads/<user_id>/<uuid>.<ext>
    filename = f"{uuid.uuid4()}.{ext}"
    return os.path.join('uploads', str(instance.owner.id), filename)

# status enum
class PhotoStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    VERIFIED = "verified", "Verified"
    FAILED = "failed", "Failed"
    FAKE = "fake", "Fake"

class PhotoSetStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    COMPLETED = "completed", "Completed"
    PROCESSING = "processing", "Processing"
    PROCESSED = "processed", "Processed"

class PhotoSet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='photo_sets'
    )
    status = models.CharField(
        max_length=20,
        choices=PhotoSetStatus.choices,
        default=PhotoSetStatus.DRAFT,
        blank=True
    )
    return_url = models.URLField(blank=True)
    notify_url = models.URLField(blank=True)
    title = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    movement_challenge = models.JSONField(default=list, blank=True)
    verification_video = models.FileField(upload_to='verification_videos/', null=True, blank=True)
    verification_sensors = models.JSONField(null=True, blank=True)

    def save(self, *args, **kwargs):
        # Generate random movement challenge if not set
        if not self.movement_challenge:
            possible_moves = ["left", "right", "up", "down"]
            self.movement_challenge = random.sample(possible_moves, k=3)
        super().save(*args, **kwargs)

    def is_external_integration(self):
        return bool(self.return_url and self.notify_url)
    def __str__(self):
        return f"PhotoSet ({self.owner}) - {self.title or self.id}"

class Photo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='photos',
        null=True,
        blank=True
    )
    photo_set = models.ForeignKey(
        PhotoSet,
        on_delete=models.CASCADE,
        related_name='photos',
        null=True,
    )
    status = models.CharField(
        max_length=20,
        choices=PhotoStatus.choices,
        default=PhotoStatus.PENDING
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to=user_directory_path)
    verification_score = models.FloatField(null=True, blank=True)

    model_scores = models.JSONField(default=dict, blank=True)
    model_analysis = models.JSONField(default=dict, blank=True)
    models_used = models.JSONField(default=list, blank=True)

    verification_info = models.JSONField(default=dict, blank=True)
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Photo {self.id} ({self.status})"
