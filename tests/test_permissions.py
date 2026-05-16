import pytest
from django.utils import timezone

from wishlists.models import Collaborator, ShareLink
from wishlists.permissions import get_role, has_role


pytestmark = pytest.mark.django_db


class Anon:
    is_authenticated = False


def test_owner_role(user, wishlist):
    assert get_role(user, wishlist) == "owner"


def test_no_access_for_strangers(other_user, wishlist):
    assert get_role(other_user, wishlist) is None


def test_anon_no_access_to_private(wishlist):
    assert get_role(Anon(), wishlist) is None


def test_public_grants_viewer(wishlist):
    wishlist.is_public = True
    wishlist.save()
    assert get_role(Anon(), wishlist) == "viewer"


def test_pending_collaborator_has_no_access(other_user, wishlist):
    Collaborator.objects.create(wishlist=wishlist, invited_email=other_user.email,
                                user=other_user, role="editor")
    assert get_role(other_user, wishlist) is None


def test_accepted_collaborator_gets_role(other_user, wishlist):
    Collaborator.objects.create(wishlist=wishlist, invited_email=other_user.email,
                                user=other_user, role="editor",
                                accepted_at=timezone.now())
    assert get_role(other_user, wishlist) == "editor"


def test_sharelink_grants_role(other_user, wishlist, user):
    sl = ShareLink.objects.create(wishlist=wishlist, role="viewer", created_by=user)
    assert get_role(other_user, wishlist, share_token=sl.token) == "viewer"


def test_revoked_sharelink_grants_nothing(other_user, wishlist, user):
    sl = ShareLink.objects.create(wishlist=wishlist, role="editor", created_by=user)
    sl.revoked_at = timezone.now()
    sl.save()
    assert get_role(other_user, wishlist, share_token=sl.token) is None


def test_sharelink_role_beats_lower_collab_role(other_user, wishlist, user):
    Collaborator.objects.create(wishlist=wishlist, invited_email=other_user.email,
                                user=other_user, role="viewer",
                                accepted_at=timezone.now())
    sl = ShareLink.objects.create(wishlist=wishlist, role="editor", created_by=user)
    assert get_role(other_user, wishlist, share_token=sl.token) == "editor"


def test_role_hierarchy():
    assert has_role("owner", "viewer")
    assert has_role("editor", "viewer")
    assert has_role("editor", "editor")
    assert not has_role("viewer", "editor")
    assert not has_role(None, "viewer")
