import pytest
from django.contrib.auth import get_user_model

from wishlists.models import Wishlist, Item


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(email="alice@example.com", password="pw12345!")


@pytest.fixture
def other_user(db):
    return get_user_model().objects.create_user(email="bob@example.com", password="pw12345!")


@pytest.fixture
def wishlist(user):
    return Wishlist.objects.create(owner=user, name="Christmas 2026", occasion="christmas")


@pytest.fixture
def item(wishlist):
    return Item.objects.create(wishlist=wishlist, name="Wool sweater", category="clothing", size="M")
