from django.contrib import admin
from .models import Photo, PhotoSet

@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display=('owner', 'status', 'verification_score', 'uploaded_at', 'photo_set', 'is_external_photo', 'model_scores',
            'model_analysis',
            'models_used',
            'verification_info')
    list_filter = ('status', 'uploaded_at', 'photo_set')
    search_fields = ('owner__username', 'photo_set__title')

    def is_external_photo(self, obj):
        return obj.photo_set.is_external_integration() if obj.photo_set else False
    
    is_external_photo.boolean = True
    is_external_photo.short_description = 'External'

@admin.register(PhotoSet)
class PhotoSetAdmin(admin.ModelAdmin):
    list_display = ('owner', 'status', 'created_at', 'return_url', 'title', 'is_external', 'photo_count')
    list_filter = ('status', 'created_at')
    search_fields = ('owner__username', 'title', 'return_url')
    readonly_fields = ('created_at', 'movement_challenge', 'is_external')

    def is_external(self, obj):
        return obj.is_external_integration()
    is_external.boolean = True
    is_external.short_description = 'External Integration'
    
    def photo_count(self, obj):
        return obj.photos.count()
    photo_count.short_description = 'Photos'

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('photos')
