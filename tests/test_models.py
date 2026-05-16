import pytest
from wishlists.models import Wishlist, Collaborator, ShareLink, Item


pytestmark = pytest.mark.django_db


def test_wishlist_str(wishlist):
    assert str(wishlist) == "Christmas 2026"


def test_ensure_public_slug_is_idempotent(wishlist):
    slug = wishlist.ensure_public_slug()
    assert slug
    assert wishlist.ensure_public_slug() == slug


def test_collaborator_token_is_unique(wishlist):
    a = Collaborator.objects.create(wishlist=wishlist, invited_email="a@x.com", role="viewer")
    b = Collaborator.objects.create(wishlist=wishlist, invited_email="b@x.com", role="editor")
    assert a.invite_token and b.invite_token and a.invite_token != b.invite_token


def test_sharelink_active_until_revoked(wishlist, user):
    sl = ShareLink.objects.create(wishlist=wishlist, role="viewer", created_by=user)
    assert sl.is_active
    from django.utils import timezone
    sl.revoked_at = timezone.now()
    sl.save()
    assert not sl.is_active


def test_priority_rank_ordering(wishlist):
    high = Item.objects.create(wishlist=wishlist, name="A", priority="high")
    low = Item.objects.create(wishlist=wishlist, name="B", priority="low")
    med = Item.objects.create(wishlist=wishlist, name="C", priority="medium")
    assert high.priority_rank < med.priority_rank < low.priority_rank


def test_mask_for_owner_respects_event_date(wishlist, user):
    from datetime import date, timedelta
    wishlist.event_date = date.today() + timedelta(days=5)
    wishlist.surprise_mode = True
    wishlist.save()
    assert wishlist.mask_for_owner(user) is True

    wishlist.event_date = date.today() - timedelta(days=1)
    wishlist.save()
    assert wishlist.mask_for_owner(user) is False


def test_mask_not_applied_to_non_owner(wishlist, other_user):
    wishlist.surprise_mode = True
    assert wishlist.mask_for_owner(other_user) is False
