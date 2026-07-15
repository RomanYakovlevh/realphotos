"""
URL configuration for RealPhotos project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from verification.views import VerificationDataUploadView, VerificationDataDetailView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from photos.views import (
    BatchPhotoUploadView, 
    PhotoDetailView, 
    PhotoUploadView, 
    PhotoSetUploadView, 
    PhotoSetDetailView,
    ExternalPhotoSetViewSet,
    ExternalPhotoView,
)
from accounts.views import GoogleJWTLoginView

external_patterns = [
    path('photoset/create/', ExternalPhotoSetViewSet.as_view({'post': 'create'}), name='external-photoset-create'),
    path('photoset/<uuid:pk>/', ExternalPhotoSetViewSet.as_view({'get': 'retrieve'}), name='external-photoset-detail'),
    path('photoset/<uuid:pk>/submit/', ExternalPhotoSetViewSet.as_view({'post': 'submit'}), name='external-photoset-submit'),
    path('photoset/<uuid:pk>/upload/', ExternalPhotoSetViewSet.as_view({'post': 'upload_images'}), name='external-photoset-upload'),
    path('photoset/<uuid:pk>/photos/<uuid:photo_id>/', ExternalPhotoSetViewSet.as_view({'delete': 'delete_photo'}), name='external-photoset-delete-photo'),
    path('photoset/<uuid:pk>/clear/', ExternalPhotoSetViewSet.as_view({'delete': 'clear_photos'}), name='external-photoset-clear'),
    path('photoset/<uuid:pk>/verify/', ExternalPhotoSetViewSet.as_view({'post': 'verify'}), name='external-photoset-verify'),
    path('external-photo/<uuid:id>', ExternalPhotoView.as_view(), name='external-photo'),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/photos/', PhotoUploadView.as_view(), name='photo-upload'),
    path('api/token/google/', GoogleJWTLoginView.as_view(), name="google_login"),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/accounts/', include('accounts.urls')),
    path('api/photos/<uuid:id>/', PhotoDetailView.as_view(), name='photo-detail'),
    path('api/verify/', VerificationDataUploadView.as_view(), name='verify_data'),
    path('api/verify/<uuid:photo>/', VerificationDataDetailView.as_view(), name='verify_data_detail'),
    path('api/photo-sets/', PhotoSetUploadView.as_view(), name='photo-set-upload'),
    path('api/photo-sets/<uuid:id>/', PhotoSetDetailView.as_view(), name='photo-set-detail'),
    path('api/photos/batch/', BatchPhotoUploadView.as_view(), name='batch-photo-upload'),
    path('api/', include(external_patterns))
]

if settings.DEBUG:
    urlpatterns+=static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
