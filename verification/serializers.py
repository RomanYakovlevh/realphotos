from rest_framework import serializers
from .models import Verification
from photos.models import Photo

class VerificationSerializer(serializers.ModelSerializer):
    photo = serializers.PrimaryKeyRelatedField(queryset=Photo.objects.all(), write_only=True)
    class Meta:
        model = Verification
        fields = ['photo', 'verification_code', 'signature', 'location']
        read_only = ['verification_code']

    def validate(self, attrs):
        photo = attrs['photo']
        if hasattr(photo, 'verification_data'):
            raise serializers.ValidationError("Verification data already exists for this photo.")
        return attrs