import random
from PIL import UnidentifiedImageError, Image
from rest_framework import serializers
from .models import Photo, PhotoSet

def validate_image(image):
    # check file type
    allowed_types = ["image/jpeg", "image/png"]
    if image.content_type not in allowed_types:
        raise serializers.ValidationError("Unsupported file type. Only JPEG and PNG are allowed.")

    # prevent extremely large files
    max_size = 10 * 1024 * 1024
    if image.size > max_size:
        raise serializers.ValidationError("Image file too large (max 10 MB).")

    # check image integrity
    try:
        img = Image.open(image)
        img.verify()
    except UnidentifiedImageError:
        raise serializers.ValidationError("Uploaded file is not a valid image.")

    return image

# Serializers with authentication

class PhotoSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    model_scores = serializers.JSONField(read_only=True)
    model_analysis = serializers.JSONField(read_only=True)
    models_used = serializers.JSONField(read_only=True)

    class Meta:
        model = Photo
        fields = [
            'id',
            'owner',
            'image',
            'uploaded_at',
            'status',
            'verification_score',
            'photo_set',
            'model_scores',
            'model_analysis',
            'models_used',
            'verification_info'
        ]
        read_only_fields = [
            'id',
            'owner',
            'uploaded_at',
            'status',
            'verification_score',
            'photo_set',
            'model_scores',
            'model_analysis',
            'models_used',
            'verification_info'
        ]

    def validate_image(self, image):
        return validate_image(image)
    
class PhotoSetSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    photo_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Photo.objects.all(),
        write_only=True
    )
    images = PhotoSerializer(many=True, read_only=True, source='photos')

    movement_challenge = serializers.ListField(read_only=True)
    verification_video = serializers.FileField(read_only=True)
    verification_sensors = serializers.JSONField(read_only=True)

    class Meta:
        model = PhotoSet
        fields = [
            'id', 'owner', 'title', 'created_at', 'photo_ids', 'images',
            'movement_challenge', 'verification_video', 'verification_sensors'
        ]
        read_only_fields = [
            'id', 'owner', 'created_at', 'images', 'movement_challenge', 
            'verification_video', 'verification_sensors'
        ]

    def create(self, validated_data):
        photo_list = validated_data.pop('photo_ids', [])
        user = self.context['request'].user

        # Create PhotoSet and generate random movement challenge
        photo_set = PhotoSet.objects.create(
            owner=user,
            movement_challenge=random.sample(
                ["left", "right", "up", "down"], k=3
            ),
            **validated_data
        )

        for photo in photo_list:
            if photo.owner != user:
                raise serializers.ValidationError("You can only attach your own photos.")
            photo.photo_set = photo_set
            photo.save()

        return photo_set
    
class BatchPhotoUploadSerializer(serializers.Serializer):
    images = serializers.ListField(
        child=serializers.ImageField(),
        allow_empty=False,
        max_length=10 
    )
    title = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def create(self, validated_data):
        user = self.context['request'].user
        images = validated_data.pop('images')
        title = validated_data.get('title', '')

        # Create PhotoSet with random movement challenge
        photo_set = PhotoSet.objects.create(
            owner=user,
            title=title,
            movement_challenge=random.sample(
                ["left", "right", "up", "down"], k=3
            )
        )

        created_photos = []
        for image in images:
            photo = Photo.objects.create(owner=user, image=image, photo_set=photo_set)
            created_photos.append(photo)

        photo_set.photos.set(created_photos)
        return photo_set
    
    def to_representation(self, instance):
        return PhotoSetSerializer(instance).data

# External Integration Serializers where no authentication required

class ExternalPhotoSetCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PhotoSet
        fields = ['return_url', 'notify_url']

    def validate(self, data):
        # return_url and notify_url are required
        if not data.get('return_url') or not data.get('notify_url'):
            raise serializers.ValidationError("return_url and notify_url are required for external integrations")
        return data

    def create(self, validated_data):
        photo_set = PhotoSet.objects.create(**validated_data)
        return photo_set
    
class ExternalPhotoSetResponseSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    photos = serializers.SerializerMethodField()
    id = serializers.UUIDField(format='hex_verbose')
    
    class Meta:
        model = PhotoSet
        fields = [
            'id', 'owner', 'created_at', 'status', 
            'return_url', 'photos'
        ]
        read_only_fields = fields
    
    def get_photos(self, obj):
        photos = obj.photos.all()
        return ExternalPhotoUploadResponseSerializer(photos, many=True).data

class ExternalPhotoUploadResponseSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = Photo
        fields = [
            'id', 'owner', 'image', 'uploaded_at', 
            'status', 'verification_score'
        ]
        read_only_fields = fields