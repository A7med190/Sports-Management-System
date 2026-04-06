import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        email='testuser@example.com',
        username='testuser',
        password='testpass123',
        role='ATHLETE',
    )


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        email='admin@example.com',
        username='admin',
        password='adminpass123',
        role='ADMIN',
    )


@pytest.fixture
def organizer_user(db):
    return User.objects.create_user(
        email='organizer@example.com',
        username='organizer',
        password='organizerpass123',
        role='ORGANIZER',
    )


@pytest.fixture
def authenticated_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def admin_client(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    return api_client


@pytest.fixture
def organizer_client(api_client, organizer_user):
    api_client.force_authenticate(user=organizer_user)
    return api_client
