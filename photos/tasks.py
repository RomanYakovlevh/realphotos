from celery import shared_task
from decimal import Decimal
import math
import requests
import traceback

from .ai import PrnuVerifier
from .models import Photo, PhotoStatus, PhotoSet
from .verification_utils import run_verification_checks
from verification.models import Verification
from photos.ai import get_all_image_verifiers
from django.urls import reverse
from django.utils import timezone
from PIL import Image, ExifTags
from photos.ai.visual_verifier import run_gpt_visual_verification


def extract_exif_data(image_path):
    try:
        img = Image.open(image_path)
        exif = img._getexif()
        if not exif:
            return {}
        exif_data = {}
        for tag_id, value in exif.items():
            tag = ExifTags.TAGS.get(tag_id, tag_id)
            exif_data[tag] = value
        return exif_data
    except Exception:
        return {}

def evaluate_exif(exif_data):
    if not exif_data:
        return {
            "adjustment": 0.0,
            "status": "missing",
            "message": "No EXIF metadata found."
        }

    has_date = "DateTime" in exif_data
    has_camera = "Model" in exif_data or "Make" in exif_data
    has_orientation = "Orientation" in exif_data
    has_software = "Software" in exif_data

    if has_date and has_camera:
        return {
            "adjustment": 2.0,
            "status": "realistic",
            "message": "EXIF metadata looks realistic."
        }

    missing_parts = []
    if not has_date: missing_parts.append("missing timestamp")
    if not has_camera: missing_parts.append("missing camera info")
    if not has_orientation: missing_parts.append("missing orientation")
    if not has_software: missing_parts.append("missing software tag")

    return {
        "adjustment": 0.0,
        "status": "partial",
        "message": f"EXIF metadata is present but incomplete ({', '.join(missing_parts)})."
    }


@shared_task
def verify_photo(photo_id):
    try:
        photo = Photo.objects.get(id=photo_id)
    except Photo.DoesNotExist:
        return "Photo not found"


    print(f"Processing photo {photo_id}")

    image_path = photo.image.path
    verifiers = get_all_image_verifiers() 

    all_scores = {}
    all_analysis = {}
    verification_info = {}

    exif_data = extract_exif_data(image_path)
    exif_result = evaluate_exif(exif_data)

    verification_info["exif"] = exif_result
    verification_info["notes"] = []

    # VISUAL INSPECTION
    gpt_result = run_gpt_visual_verification(image_path)
    gpt_raw = gpt_result["raw_score"]
    gpt_reason = gpt_result["reason"]

    # Scale score 0–100 to scale from -20 to +20
    visual_scaled = ((gpt_raw - 50) / 50) * 20
    visual_scaled = max(-20, min(20, visual_scaled))

    verification_info["gpt_visual"] = {
        "raw_score": gpt_raw,
        "scaled_adjustment": visual_scaled,
        "reason": gpt_reason
    }

    # Run verification through each model
    for model_name, verifier in verifiers.items():
        try:
            if type(verifier) is PrnuVerifier:
                photoset_photo_paths = [photo_iter.image.path for photo_iter in Photo.objects.filter(photo_set_id=photo.photo_set.id) if photo_iter.id != photo.id]
                label, score = verifier.predict(image_path, photoset_photo_paths)
            else:
                label, score, proof_path = verifier.predict(image_path)
            print(f"Model {model_name}: Score {score}, Label {label}")

            from django.conf import settings
            if proof_path is not None and model_name == "ela_cnn_analyzer":
                verification_info["ela_image"] = settings.MEDIA_URL + proof_path

            
            if score is not None:
                all_scores[model_name] = float(score)
                all_analysis[model_name] = {
                    'label': label,
                    'confidence': float(score),
                    'timestamp': str(timezone.now())
                }
            else:
                all_scores[model_name] = 0.0
                all_analysis[model_name] = {
                    'label': label,
                    'error': 'Score was None',
                    'timestamp': str(timezone.now())
                }
            
        except Exception as e:
            print(f"Error in model {model_name}: {e}")
            traceback.print_exc()
            all_scores[model_name] = 0.0
            all_analysis[model_name] = {
                'error': str(e),
                'timestamp': str(timezone.now())
            }

    # Update photo with all model scores
    photo.model_scores = all_scores
    photo.model_analysis = all_analysis
    photo.models_used = list(verifiers.keys())
    photo.verification_info = verification_info
    
    # Calculate overall status based on all models
    valid_scores = [score for score in all_scores.values() if score is not None and score > 0]
    
    # use simple avg
    if valid_scores:
        overall_score = (sum(valid_scores) / len(valid_scores))
    else:
        overall_score = 0.0
        photo.status = PhotoStatus.FAKE

    # Apply EXIF adjustment
    overall_score += exif_result.get("adjustment", 0)
    overall_score += visual_scaled

    overall_score = max(0, min(100, overall_score))

    photo.verification_score = overall_score

    print(f"Photo {photo.id} EXIF adjustment: {exif_result.get('adjustment')}")
    print(f"Photo {photo.id} overall_score before save: {overall_score}")

    # Determine final status
    if overall_score >= 50:
        photo.status = PhotoStatus.VERIFIED
    else:
        photo.status = PhotoStatus.FAKE

    # Create Verification record if verified (probably no need for that)
    if photo.status == PhotoStatus.VERIFIED:
        Verification.objects.create(
            photo=photo,
            verification_code="demo-code",
            signature="demo-signature",
            location="demo-location"
        )
    photo.save()
    return f"Photo {photo.id} verification done with {len(verifiers)} models, status={photo.status}, score={overall_score}"


@shared_task(bind=True, max_retries=3)
def notify_photoset_vendor(self, photoset_id):
    photoset = PhotoSet.objects.get(id=photoset_id)
    payload = {
        'photoset_id': str(photoset.id),
        'photos': [str(photo.id) for photo in photoset.photos.all()],
    }
    try:
        response = requests.post(photoset.notify_url, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except requests.exceptions.RequestException as exc:
        raise self.retry(exc=exc, countdown=60)
