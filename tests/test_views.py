import pytest
from datetime import date, timedelta
from django.urls import reverse
from django.utils import timezone

from wishlists.models import Wishlist, Item, Collaborator, ShareLink, Status


pytestmark = pytest.mark.django_db


def login(client, user):
    client.force_login(user)


def test_dashboard_requires_login(client):
    resp = client.get(reverse("wishlists:dashboard"))
    assert resp.status_code == 302
    assert "/accounts/login/" in resp["Location"]


def test_owner_sees_detail(client, user, wishlist):
    login(client, user)
    resp = client.get(reverse("wishlists:detail", args=[wishlist.pk]))
    assert resp.status_code == 200
    assert wishlist.name in resp.content.decode()


def test_stranger_404s_on_private(client, other_user, wishlist):
    login(client, other_user)
    resp = client.get(reverse("wishlists:detail", args=[wishlist.pk]))
    assert resp.status_code == 404


def test_public_url_works_anonymously(client, wishlist):
    wishlist.is_public = True
    wishlist.ensure_public_slug()
    wishlist.save()
    resp = client.get(reverse("wishlists:public", args=[wishlist.public_slug]))
    assert resp.status_code == 200


def test_public_404_when_toggled_off(client, wishlist):
    wishlist.is_public = True
    wishlist.public_slug = "abc123"
    wishlist.save()
    wishlist.is_public = False
    wishlist.save()
    resp = client.get(reverse("wishlists:public", args=["abc123"]))
    assert resp.status_code == 404


def test_surprise_mode_masks_purchased_for_owner(client, user, other_user, wishlist):
    wishlist.surprise_mode = True
    wishlist.event_date = date.today() + timedelta(days=10)
    wishlist.save()
    item = Item.objects.create(wishlist=wishlist, name="Secret gift", status=Status.PURCHASED, purchased_by=other_user)

    login(client, user)
    resp = client.get(reverse("wishlists:detail", args=[wishlist.pk]))
    body = resp.content.decode()
    assert "Secret gift" in body
    assert "Purchased" not in body  # masked to Wanted
    assert "Wanted" in body


def test_surprise_mode_reveals_after_event(client, user, other_user, wishlist):
    wishlist.surprise_mode = True
    wishlist.event_date = date.today() - timedelta(days=1)
    wishlist.save()
    Item.objects.create(wishlist=wishlist, name="Old gift", status=Status.PURCHASED, purchased_by=other_user)

    login(client, user)
    resp = client.get(reverse("wishlists:detail", args=[wishlist.pk]))
    assert "Purchased" in resp.content.decode()


def test_editor_can_create_item(client, other_user, user, wishlist):
    Collaborator.objects.create(wishlist=wishlist, invited_email=other_user.email,
                                user=other_user, role="editor",
                                accepted_at=timezone.now())
    login(client, other_user)
    resp = client.post(
        reverse("wishlists:item_create", args=[wishlist.pk]),
        {"name": "New item", "store": "", "price": "",
         "priority": "medium", "category": "other", "size": "",
         "url": "", "notes": "", "status": "wanted"},
        HTTP_HX_REQUEST="true",
    )
    assert resp.status_code == 200
    assert Item.objects.filter(wishlist=wishlist, name="New item").exists()


def test_viewer_cannot_create_item(client, other_user, wishlist):
    Collaborator.objects.create(wishlist=wishlist, invited_email=other_user.email,
                                user=other_user, role="viewer",
                                accepted_at=timezone.now())
    login(client, other_user)
    resp = client.post(reverse("wishlists:item_create", args=[wishlist.pk]),
                       {"name": "Nope"})
    assert resp.status_code == 404


def test_accept_invite_grants_access(client, other_user, wishlist):
    collab = Collaborator.objects.create(
        wishlist=wishlist, invited_email=other_user.email, role="viewer"
    )
    login(client, other_user)
    resp = client.get(reverse("wishlists:accept_invite", args=[collab.invite_token]))
    assert resp.status_code == 302
    collab.refresh_from_db()
    assert collab.user == other_user
    assert collab.accepted_at is not None


def test_revoked_sharelink_blocks_entry(client, other_user, wishlist, user):
    sl = ShareLink.objects.create(wishlist=wishlist, role="viewer", created_by=user)
    sl.revoked_at = timezone.now()
    sl.save()
    login(client, other_user)
    resp = client.get(reverse("wishlists:share_link_enter", args=[sl.token]))
    assert resp.status_code == 404


def test_item_cycle_status_progresses(client, user, wishlist):
    item = Item.objects.create(wishlist=wishlist, name="Thing", status=Status.WANTED)
    login(client, user)
    resp = client.post(reverse("wishlists:item_cycle_status", args=[wishlist.pk, item.pk]),
                       HTTP_HX_REQUEST="true")
    assert resp.status_code == 200
    item.refresh_from_db()
    assert item.status == Status.PURCHASED


def test_toggle_public_creates_slug(client, user, wishlist):
    login(client, user)
    assert not wishlist.is_public
    resp = client.post(reverse("wishlists:toggle_public", args=[wishlist.pk]),
                       HTTP_HX_REQUEST="true")
    assert resp.status_code == 200
    wishlist.refresh_from_db()
    assert wishlist.is_public
    assert wishlist.public_slug
