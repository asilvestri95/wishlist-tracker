from functools import wraps
from django.http import Http404
from django.shortcuts import get_object_or_404

from .models import Wishlist, Collaborator, ShareLink, Role


ROLE_RANK = {None: 0, "viewer": 1, "editor": 2, "owner": 3}


def get_role(user, wishlist, share_token=None):
    """Return the strongest role this user has on the wishlist, or None."""
    if user.is_authenticated and user == wishlist.owner:
        return "owner"

    role = None

    if user.is_authenticated:
        collab = Collaborator.objects.filter(
            wishlist=wishlist, user=user, accepted_at__isnull=False
        ).first()
        if collab:
            role = collab.role

    if share_token:
        link = ShareLink.objects.filter(
            wishlist=wishlist, token=share_token, revoked_at__isnull=True
        ).first()
        if link and ROLE_RANK[link.role] > ROLE_RANK[role]:
            role = link.role

    if role is None and wishlist.is_public:
        role = "viewer"

    return role


def has_role(role, required):
    return ROLE_RANK.get(role, 0) >= ROLE_RANK[required]


def require_role(required):
    """Decorator: fetch wishlist by pk kwarg, enforce minimum role. Stashes role on request."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, pk, *args, **kwargs):
            wishlist = get_object_or_404(Wishlist, pk=pk)
            share_token = request.session.get(f"share_token:{wishlist.pk}")
            role = get_role(request.user, wishlist, share_token=share_token)
            if not has_role(role, required):
                raise Http404
            request.wishlist = wishlist
            request.wishlist_role = role
            return view(request, pk, *args, **kwargs)
        return wrapped
    return decorator


def owner_only(view):
    return require_role("owner")(view)
