from .models import Wishlist, Collaborator


def sidebar_lists(request):
    """Provide the sidebar's list collections on every authenticated page."""
    if not request.user.is_authenticated:
        return {}
    owned = Wishlist.objects.filter(owner=request.user).order_by("occasion", "name")
    shared_ids = Collaborator.objects.filter(
        user=request.user, accepted_at__isnull=False
    ).values_list("wishlist_id", flat=True)
    shared = Wishlist.objects.filter(id__in=shared_ids).order_by("name")
    return {"sidebar_owned": owned, "sidebar_shared": shared}
