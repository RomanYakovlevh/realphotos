import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

@pytest.mark.django_db
def test_api_clears_score_if_sent():
    # Create user
    user = User.objects.create_user(username="user1", password="pass1234")

    # Generate JWT tokens
    refresh = RefreshToken.for_user(user)
    access_token = str(refresh.access_token)

    # Set up client with JWT token
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

    # Create a test image
    img = SimpleUploadedFile("ai-generated-8794203_1280_h3lxO6H.png", b"file_content", content_type="image/jpeg")

    # Make POST request including a verification_score
    response = client.post("/api/photos/", {"image": img, "verification_score": 99}, format='multipart')

    # Assertions
    assert response.status_code == 201
    assert response.data["verification_score"] is None
