"""Account settings must not depend on the user holding a legacy API token (PROD-3995).

Every user in the Synthspec production copy lacks a legacy token, so Account & Settings, including its
Personal Access Token page, returned HTTP 500 with Token.DoesNotExist before this change.
"""

import pytest
from rest_framework.authtoken.models import Token

ACCOUNT_PAGES = ('/user/account/', '/user/account/personal-access-token')


@pytest.mark.django_db
@pytest.mark.parametrize('path', ACCOUNT_PAGES)
def test_account_pages_load_without_a_legacy_token(business_client, path):
    Token.objects.filter(user=business_client.user).delete()

    response = business_client.get(path)

    assert response.status_code == 200
    assert not Token.objects.filter(user=business_client.user).exists()


@pytest.mark.django_db
@pytest.mark.parametrize('path', ACCOUNT_PAGES)
def test_account_pages_still_show_an_existing_legacy_token(business_client, path):
    token = Token.objects.get(user=business_client.user)

    response = business_client.get(path)

    assert response.status_code == 200
    assert token.key in response.content.decode()


@pytest.mark.django_db
def test_current_user_token_is_null_without_a_legacy_token(business_client):
    Token.objects.filter(user=business_client.user).delete()

    response = business_client.get('/api/current-user/token')

    assert response.status_code == 200
    assert response.json() == {'token': None}
    assert not Token.objects.filter(user=business_client.user).exists()


@pytest.mark.django_db
def test_current_user_token_returns_an_existing_legacy_token(business_client):
    token = Token.objects.get(user=business_client.user)

    response = business_client.get('/api/current-user/token')

    assert response.status_code == 200
    assert response.json() == {'token': token.key}


@pytest.mark.django_db
def test_reset_creates_the_first_legacy_token(business_client):
    Token.objects.filter(user=business_client.user).delete()

    response = business_client.post('/api/current-user/reset-token/')

    assert response.status_code == 201
    token = Token.objects.get(user=business_client.user)
    assert response.json() == {'token': token.key}
    assert business_client.get('/api/current-user/token').json() == {'token': token.key}
