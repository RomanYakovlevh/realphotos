from django.shortcuts import render
from rest_framework import generics, permissions, mixins
from rest_framework.exceptions import PermissionDenied
from .models import Verification
from .serializers import VerificationSerializer


# POST: Upload verification data for image
class VerificationDataUploadView(generics.ListCreateAPIView):
    serializer_class = VerificationSerializer
    permission_classes=[permissions.IsAuthenticated]
    queryset = Verification.objects.all()

# GET: Retrieve verification data for image
# Format: api/verify/image_id
class VerificationDataDetailView(generics.RetrieveAPIView, mixins.DestroyModelMixin, mixins.RetrieveModelMixin):
    queryset = Verification.objects.all()
    serializer_class = VerificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'photo'

    def get_object(self):
        verification = super().get_object()
        return verification

    def get(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        return self.destroy(request, *args, **kwargs)


