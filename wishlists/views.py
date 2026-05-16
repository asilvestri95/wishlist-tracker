from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods

from .forms import (
    WishlistForm, ItemForm, ExternalLinkForm,
    CollaboratorInviteForm, ShareLinkForm,
)
from .models import Wishlist, Item, ExternalLink, Collaborator, ShareLink, Status, Role
from .permissions import get_role, has_role, require_role


User = get_user_model()


# ---------- helpers ----------

def _masked_items(wishlist, viewer):
    """Return items list with surprise-mode masking applied for the owner."""
    items = list(wishlist.items.select_related("purchased_by").all())
    items.sort(key=lambda i: (i.priority_rank, i.position, -i.created_at.timestamp()))
    if wishlist.mask_for_owner(viewer):
        for it in items:
            if it.status == Status.PURCHASED:
                it.status = Status.WANTED
                it.purchased_by = None
                it._was_masked = True
    return items


def _list_context(request, wishlist, role):
    items = _masked_items(wishlist, request.user if request.user.is_authenticated else None)
    return {
        "wishlist": wishlist,
        "items": items,
        "external_links": wishlist.external_links.all(),
        "role": role,
        "can_edit": has_role(role, "editor"),
        "is_owner": role == "owner",
        "Status": Status,
    }


# ---------- dashboard ----------

@login_required
def dashboard(request):
    owned = Wishlist.objects.filter(owner=request.user)
    shared_ids = Collaborator.objects.filter(
        user=request.user, accepted_at__isnull=False
    ).values_list("wishlist_id", flat=True)
    shared = Wishlist.objects.filter(id__in=shared_ids)
    return render(request, "wishlists/dashboard.html", {
        "owned": owned, "shared": shared,
    })


# ---------- wishlist CRUD ----------

@login_required
def list_create(request):
    if request.method == "POST":
        form = WishlistForm(request.POST)
        if form.is_valid():
            wl = form.save(commit=False)
            wl.owner = request.user
            wl.save()
            messages.success(request, "List created.")
            return redirect(wl)
    else:
        form = WishlistForm()
    return render(request, "wishlists/list_form.html", {"form": form, "wishlist": None})


@require_role("viewer")
def list_detail(request, pk):
    wishlist = request.wishlist
    ctx = _list_context(request, wishlist, request.wishlist_role)
    return render(request, "wishlists/list_detail.html", ctx)


@require_role("owner")
def list_edit(request, pk):
    wishlist = request.wishlist
    if request.method == "POST":
        form = WishlistForm(request.POST, instance=wishlist)
        if form.is_valid():
            form.save()
            messages.success(request, "List updated.")
            return redirect(wishlist)
    else:
        form = WishlistForm(instance=wishlist)
    return render(request, "wishlists/list_form.html", {"form": form, "wishlist": wishlist})


@require_role("owner")
@require_POST
def list_delete(request, pk):
    request.wishlist.delete()
    messages.success(request, "List deleted.")
    return redirect("wishlists:dashboard")


@require_role("owner")
@require_POST
def list_toggle_public(request, pk):
    wl = request.wishlist
    wl.is_public = not wl.is_public
    if wl.is_public:
        wl.ensure_public_slug()
    wl.save()
    return render(request, "wishlists/partials/_public_section.html", {"wishlist": wl})


# ---------- items ----------

@require_role("editor")
def item_create(request, pk):
    wishlist = request.wishlist
    if request.method == "POST":
        form = ItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.wishlist = wishlist
            item.save()
            if request.htmx:
                return render(request, "wishlists/partials/_item_row.html",
                              {"item": item, "wishlist": wishlist, "can_edit": True,
                               "is_owner": request.wishlist_role == "owner", "Status": Status,
                               "oob_clear_form": True})
            return redirect(wishlist)
    else:
        form = ItemForm()
    return render(request, "wishlists/partials/_item_form.html",
                  {"form": form, "wishlist": wishlist, "item": None})


@require_role("editor")
def item_edit(request, pk, item_id):
    item = get_object_or_404(Item, pk=item_id, wishlist=request.wishlist)
    if request.method == "POST":
        form = ItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            if request.htmx:
                return render(request, "wishlists/partials/_item_row.html",
                              {"item": item, "wishlist": request.wishlist, "can_edit": True,
                               "is_owner": request.wishlist_role == "owner", "Status": Status})
            return redirect(request.wishlist)
    else:
        form = ItemForm(instance=item)
    return render(request, "wishlists/partials/_item_form.html",
                  {"form": form, "wishlist": request.wishlist, "item": item})


@require_role("editor")
@require_POST
def item_delete(request, pk, item_id):
    item = get_object_or_404(Item, pk=item_id, wishlist=request.wishlist)
    item.delete()
    if request.htmx:
        return HttpResponse("")
    return redirect(request.wishlist)


@require_role("editor")
@require_POST
def item_cycle_status(request, pk, item_id):
    item = get_object_or_404(Item, pk=item_id, wishlist=request.wishlist)
    order = [Status.WANTED, Status.PURCHASED, Status.RECEIVED]
    try:
        idx = order.index(item.status)
    except ValueError:
        idx = -1
    new_status = order[(idx + 1) % len(order)]
    item.status = new_status
    if new_status == Status.PURCHASED and request.user.is_authenticated:
        item.purchased_by = request.user
    elif new_status == Status.WANTED:
        item.purchased_by = None
    item.save()

    # Re-mask if owner with surprise mode
    if request.wishlist.mask_for_owner(request.user) and item.status == Status.PURCHASED:
        item.status = Status.WANTED
        item.purchased_by = None
        item._was_masked = True

    return render(request, "wishlists/partials/_item_row.html",
                  {"item": item, "wishlist": request.wishlist, "can_edit": True,
                   "is_owner": request.wishlist_role == "owner", "Status": Status})


# ---------- external links ----------

@require_role("editor")
@require_POST
def external_link_create(request, pk):
    form = ExternalLinkForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Invalid")
    link = form.save(commit=False)
    link.wishlist = request.wishlist
    link.save()
    return render(request, "wishlists/partials/_external_link.html",
                  {"link": link, "wishlist": request.wishlist, "can_edit": True})


@require_role("editor")
@require_POST
def external_link_delete(request, pk, link_id):
    link = get_object_or_404(ExternalLink, pk=link_id, wishlist=request.wishlist)
    link.delete()
    return HttpResponse("")


# ---------- sharing: invites ----------

@require_role("owner")
def share_panel(request, pk):
    wl = request.wishlist
    if wl.is_public:
        wl.ensure_public_slug()
        if not wl.public_slug:
            wl.save()
    return render(request, "wishlists/partials/_share_panel.html", {
        "wishlist": wl,
        "collaborators": wl.collaborators.select_related("user").all(),
        "share_links": wl.share_links.filter(revoked_at__isnull=True),
        "invite_form": CollaboratorInviteForm(),
        "link_form": ShareLinkForm(),
        "site_url": getattr(settings, "SITE_URL", ""),
    })


@require_role("owner")
@require_POST
def collaborator_invite(request, pk):
    form = CollaboratorInviteForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Invalid")
    email = form.cleaned_data["email"].lower()
    role = form.cleaned_data["role"]
    collab, created = Collaborator.objects.get_or_create(
        wishlist=request.wishlist, invited_email=email,
        defaults={"role": role},
    )
    if not created:
        collab.role = role
        collab.save(update_fields=["role"])
    # Auto-bind if user already exists
    existing = User.objects.filter(email__iexact=email).first()
    if existing and collab.user_id is None:
        collab.user = existing
        collab.save(update_fields=["user"])

    invite_url = request.build_absolute_uri(
        reverse("wishlists:accept_invite", args=[collab.invite_token])
    )
    try:
        send_mail(
            subject=f"You're invited to '{request.wishlist.name}'",
            message=(
                f"{request.user.short_name} invited you to {role} their wishlist "
                f"'{request.wishlist.name}'.\n\nAccept here: {invite_url}\n"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=True,
        )
    except Exception:
        pass
    return share_panel(request, pk)


@require_role("owner")
@require_POST
def collaborator_remove(request, pk, collab_id):
    collab = get_object_or_404(Collaborator, pk=collab_id, wishlist=request.wishlist)
    collab.delete()
    return share_panel(request, pk)


@login_required
def accept_invite(request, token):
    collab = get_object_or_404(Collaborator, invite_token=token)
    if collab.user and collab.user != request.user:
        raise Http404
    collab.user = request.user
    collab.accepted_at = timezone.now()
    collab.save()
    messages.success(request, f"You now have {collab.role} access to '{collab.wishlist.name}'.")
    return redirect(collab.wishlist)


# ---------- sharing: tokenized share links ----------

@require_role("owner")
@require_POST
def share_link_create(request, pk):
    form = ShareLinkForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Invalid")
    ShareLink.objects.create(
        wishlist=request.wishlist,
        role=form.cleaned_data["role"],
        created_by=request.user,
    )
    return share_panel(request, pk)


@require_role("owner")
@require_POST
def share_link_revoke(request, pk, link_id):
    link = get_object_or_404(ShareLink, pk=link_id, wishlist=request.wishlist)
    link.revoked_at = timezone.now()
    link.save()
    return share_panel(request, pk)


def share_link_enter(request, token):
    link = get_object_or_404(ShareLink, token=token, revoked_at__isnull=True)
    if not request.user.is_authenticated:
        return redirect(f"{reverse('account_login')}?next={request.path}")
    request.session[f"share_token:{link.wishlist_id}"] = token
    messages.success(request, f"You have {link.role} access to '{link.wishlist.name}' via shared link.")
    return redirect(link.wishlist)


# ---------- public view ----------

def public_view(request, slug):
    wishlist = get_object_or_404(Wishlist, public_slug=slug, is_public=True)
    items = _masked_items(wishlist, None)
    return render(request, "wishlists/public_list.html", {
        "wishlist": wishlist,
        "items": items,
        "external_links": wishlist.external_links.all(),
        "Status": Status,
    })
