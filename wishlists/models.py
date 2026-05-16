import secrets
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


def _token(nbytes=24):
    return secrets.token_urlsafe(nbytes)


class Occasion(models.TextChoices):
    BIRTHDAY = "birthday", "Birthday"
    CHRISTMAS = "christmas", "Christmas"
    ANNIVERSARY = "anniversary", "Anniversary"
    OTHER = "other", "Other"


class Priority(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"


class Status(models.TextChoices):
    WANTED = "wanted", "Wanted"
    PURCHASED = "purchased", "Purchased"
    RECEIVED = "received", "Received"


class Category(models.TextChoices):
    CLOTHING = "clothing", "Clothing"
    ELECTRONICS = "electronics", "Electronics"
    BOOKS = "books", "Books"
    HOME = "home", "Home"
    OTHER = "other", "Other"


class Role(models.TextChoices):
    VIEWER = "viewer", "Viewer"
    EDITOR = "editor", "Editor"


class Wishlist(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_lists")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    occasion = models.CharField(max_length=20, choices=Occasion.choices, default=Occasion.OTHER)
    event_date = models.DateField(null=True, blank=True)
    surprise_mode = models.BooleanField(default=True)
    is_public = models.BooleanField(default=False)
    public_slug = models.CharField(max_length=64, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("wishlists:detail", args=[self.pk])

    def ensure_public_slug(self):
        if not self.public_slug:
            self.public_slug = _token(12)
        return self.public_slug

    @property
    def event_passed(self):
        return bool(self.event_date and self.event_date <= timezone.localdate())

    def mask_for_owner(self, viewer):
        """When surprise_mode is on and the viewer is the owner and the event hasn't passed,
        owner sees purchased items as if they were still 'wanted'."""
        return self.surprise_mode and viewer == self.owner and not self.event_passed


class Item(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=200)
    store = models.CharField(max_length=120, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    notes = models.TextField(blank=True)
    url = models.URLField(blank=True, max_length=500)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WANTED)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    size = models.CharField(max_length=40, blank=True)
    purchased_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="claimed_items"
    )
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "-created_at"]

    def __str__(self):
        return self.name

    @property
    def priority_rank(self):
        return {"high": 0, "medium": 1, "low": 2}.get(self.priority, 3)


class ExternalLink(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name="external_links")
    label = models.CharField(max_length=120)
    url = models.URLField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.label


class Collaborator(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name="collaborators")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="collaborations"
    )
    invited_email = models.EmailField()
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.VIEWER)
    invite_token = models.CharField(max_length=64, unique=True, default=_token)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("wishlist", "invited_email")]
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.invited_email} on {self.wishlist} ({self.role})"

    @property
    def is_accepted(self):
        return self.accepted_at is not None


class ShareLink(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name="share_links")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.VIEWER)
    token = models.CharField(max_length=64, unique=True, default=_token)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_active(self):
        return self.revoked_at is None
