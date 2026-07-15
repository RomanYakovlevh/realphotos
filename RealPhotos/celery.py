import os
from celery import Celery
from celery.signals import worker_process_init
from photos.ai import get_all_image_verifiers

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "RealPhotos.settings")
app = Celery("RealPhotos")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

@worker_process_init.connect
def load_ai_model(**kwargs):
    print("Preloading AI models...")
    
    # Preload all models for multi-model verification
    all_verifiers = get_all_image_verifiers()
    print(f"All models preloaded: {list(all_verifiers.keys())}")
    try:
        print("Model warm-up completed")
    except Exception as e:
        print(f"Model warm-up warning: {e}")