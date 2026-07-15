import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from photos.models import Photo
from verification.models import Verification

pytestmark = pytest.mark.django_db


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user(username="testuser", password="testpass")


@pytest.fixture
def authenticated_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def photo(user):
    return Photo.objects.create(
        owner=user,
        image="media/uploads/test.jpg",
        verification_score=0.0
    )



def test_can_upload_verification_data(authenticated_client, photo):
    url = reverse("verify_data")
    data = {
        "photo": photo.id,
        "verification_code": "sakljk222",
        "signature": "abc123",
        "location": "59.4370,24.7536"
    }
    response = authenticated_client.post(url, data, format="json")

    assert response.status_code == 201
    assert Verification.objects.count() == 1
    verification = Verification.objects.first()
    assert verification.photo == photo
    assert verification.signature == "abc123"



def test_can_delete_verification_data(authenticated_client, photo):
    # create verification data
    verification = Verification.objects.create(
        photo=photo,
        verification_code = "sakljk222",
        signature="abc123",
        location="59.4370,24.7536"
    )

    url = reverse("verify_data_detail", kwargs={"photo": photo.id})
    response = authenticated_client.delete(url)

    assert response.status_code == 204
    assert Verification.objects.count() == 0



def test_cannot_add_verification_to_photo_that_already_has_it(authenticated_client, photo):
    # create verification data
    Verification.objects.create(
        photo=photo,
        verification_code ="sakljk222",
        signature="existing",
        location="59.4370,24.7536"
    )

    url = reverse("verify_data")
    # New verification data to same photo
    data = {
        "photo": photo.id,
        "verification_code": "aakljk222",
        "signature": "new-signature",
        "location": "59.4380,24.7520"
    }

    response = authenticated_client.post(url, data, format="json")

    assert response.status_code == 400
    errors = response.data
    assert "already exists" in str(errors).lower()
    assert Verification.objects.count() == 1