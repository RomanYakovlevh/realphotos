import uuid
from django.shortcuts import render
from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from RealPhotos.utils import get_new_access_token
from .models import Photo, PhotoSet, PhotoSetStatus
from .serializers import (
    PhotoSerializer, 
    PhotoSetSerializer,
    BatchPhotoUploadSerializer,
    ExternalPhotoSetCreateSerializer,
    ExternalPhotoSetResponseSerializer,
    ExternalPhotoUploadResponseSerializer,
    validate_image
)
from .tasks import notify_photoset_vendor, verify_photo

def create_owner():
    User = get_user_model()
    random_username = f"external_{uuid.uuid4()}"
    
    user = User.objects.create(
        username=random_username,
        email=f"{random_username}@external.com",
        is_active=False,
        password=str(uuid.uuid4())
    )
    return user

# with token auth

class PhotoUploadView(generics.ListCreateAPIView):
    serializer_class = PhotoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Photo.objects.filter(
            owner=self.request.user,
            status__in=['verified', 'fake']
        ).order_by('-uploaded_at')
    
    def perform_create(self, serializer):
        photo = serializer.save(owner=self.request.user)
        verify_photo.delay(str(photo.id))
        self.refresh_token = get_new_access_token(self.request.user)

class BatchPhotoUploadView(generics.CreateAPIView):
    serializer_class = BatchPhotoUploadSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        photo_set = serializer.save()
        for photo in photo_set.photos.all():
            verify_photo.delay(str(photo.id))

class PhotoDetailView(generics.RetrieveDestroyAPIView):
    queryset = Photo.objects.all()
    serializer_class = PhotoSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        response.data['access_token'] = get_new_access_token(request.user)
        return response

    def delete(self, request, *args, **kwargs):
        photo = self.get_object()
        if photo.owner != request.user:
            raise PermissionDenied("No permission to delete this photo.")
        response = super().delete(request, *args, **kwargs)
        response.data = {
            'detail': 'Photo deleted',
            'access_token': get_new_access_token(request.user)
        }
        return response

class PhotoSetDetailView(generics.RetrieveDestroyAPIView):
    queryset = PhotoSet.objects.prefetch_related('photos')
    serializer_class = PhotoSetSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        response.data['access_token'] = get_new_access_token(request.user)
        return response

    def delete(self, request, *args, **kwargs):
        photo_set = self.get_object()
        if photo_set.owner != request.user:
            raise PermissionDenied("No permission to delete this photo set.")
        response = super().delete(request, *args, **kwargs)
        response.data = {
            'detail': 'Photo set deleted',
            'access_token': get_new_access_token(request.user)
        }
        return response

class PhotoSetUploadView(generics.ListCreateAPIView):
    serializer_class = PhotoSetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            PhotoSet.objects
            .filter(owner=self.request.user)
            .prefetch_related('photos')
            .order_by('-created_at')
        )

    def perform_create(self, serializer):
        serializer.save()

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        response.data['access_token'] = get_new_access_token(request.user)
        return response


## for external integration
# no authentication, includes return and notify urls, statuses

class ExternalPhotoSetViewSet(viewsets.ViewSet):
    permission_classes = [permissions.AllowAny]

    def create(self, request):
        serializer = ExternalPhotoSetCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ext_owner = create_owner()
        photo_set = serializer.save(id=uuid.uuid4(), owner=ext_owner, status='draft', **serializer.validated_data)
        return Response(ExternalPhotoSetResponseSerializer(photo_set).data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk=None):
        try:
            photo_set = PhotoSet.objects.get(id=pk)
            return Response(ExternalPhotoSetResponseSerializer(photo_set).data)
        except PhotoSet.DoesNotExist:
            return Response({"error":"PhotoSet not found"}, status=404)

    @action(detail=True, methods=['post'])
    def upload_images(self, request, pk=None):
        try:
            photo_set = PhotoSet.objects.get(id=pk)
            if photo_set.status != 'draft':
                return Response({"error":"Cannot upload to completed PhotoSet"}, status=400)

            images = request.FILES.getlist('images')
            if not images:
                return Response({"error":"No images provided"}, status=400)

            uploaded = []
            for img in images:
                validate_image(img)
                photo = Photo.objects.create(image=img, photo_set=photo_set, owner=photo_set.owner)
                uploaded.append({
                    "id": str(photo.id),
                    "owner": str(photo_set.owner.id),
                    "image": photo.image.url,
                    "uploaded_at": photo.uploaded_at.isoformat(),
                    "status": photo.status,
                    "verification_score": photo.verification_score
                })

            return Response({"photoset_id": str(photo_set.id), "uploaded_photos": uploaded}, status=201)
        except PhotoSet.DoesNotExist:
            return Response({"error":"PhotoSet not found"}, status=404)

    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        try:
            photoset = PhotoSet.objects.get(id=pk)
            if photoset.status != PhotoSetStatus.DRAFT:
                return Response(
                    {"error": "Verification already started or completed"},
                    status=400
                )

            # Lock the set so no more changes
            photoset.status = PhotoSetStatus.PROCESSED
            photoset.save()

            # Start verification tasks
            for photo in photoset.photos.all():
                verify_photo.delay(str(photo.id))

            return Response(
                {"status": "verification_started"},
                status=202
            )

        except PhotoSet.DoesNotExist:
            return Response({"error": "PhotoSet not found"}, status=404)


    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        try:
            photoset = PhotoSet.objects.get(id=pk)

            if photoset.status != 'processed':
                return Response({"error": "PhotoSet already submitted"}, status=400)

            # NEW: require verification first
            if any(p.verification_score is None for p in photoset.photos.all()):
                return Response(
                    {"error": "Verify photos before submitting"},
                    status=400
                )

            photoset.status = 'completed'
            photoset.save()

            notify_photoset_vendor.delay(str(pk))

            return Response(
                {"status": "PhotoSet submitted"},
                status=201,
                headers={"Location": photoset.return_url}
            )

        except PhotoSet.DoesNotExist:
            return Response({"error": "PhotoSet not found"}, status=404)

        
    @action(detail=True, methods=['delete'], url_path='photos/(?P<photo_id>[^/.]+)')
    def delete_photo(self, request, pk=None, photo_id=None):
        try:
            photo_set = PhotoSet.objects.get(id=pk)
            photo = Photo.objects.get(id=photo_id, photo_set=photo_set)

            # delete actual image file
            if photo.image:
                photo.image.delete(save=False)

            photo.delete()
            return Response({"detail": "Photo deleted"}, status=204)

        except PhotoSet.DoesNotExist:
            return Response({"error": "PhotoSet not found"}, status=404)
        except Photo.DoesNotExist:
            return Response({"error": "Photo not found"}, status=404)
        
    @action(detail=True, methods=['delete'], url_path='clear')
    def clear_photos(self, request, pk=None):
        try:
            photoset = PhotoSet.objects.get(id=pk)
        except PhotoSet.DoesNotExist:
            return Response({"error": "PhotoSet not found"}, status=404)

        if photoset.status != 'draft':
            return Response(
                {"error": "Cannot clear photos from a completed PhotoSet"},
                status=400
            )

        photos = photoset.photos.all()
        deleted_count = 0

        for photo in photos:
            try:
                # delete file manually (ignore missing file errors)
                if photo.image:
                    try:
                        photo.image.delete(save=False)
                    except Exception:
                        pass  # file missing or locked

                photo.delete()
                deleted_count += 1

            except Exception as e:
                # log or at least return safe error format
                print("Error deleting a photo:", e)
                continue

        return Response(
            {"detail": f"Cleared {deleted_count} photos"},
            status=200
        )

class ExternalPhotoView(generics.RetrieveAPIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = PhotoSerializer
    lookup_field = 'id'

    queryset = Photo.objects.all()


