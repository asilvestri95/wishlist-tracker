from django.contrib import admin
from .models import Wishlist, Item, ExternalLink, Collaborator, ShareLink


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "occasion", "event_date", "is_public", "surprise_mode")
    list_filter = ("occasion", "is_public", "surprise_mode")
    search_fields = ("name", "owner__email")


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("name", "wishlist", "priority", "status", "category", "price")
    list_filter = ("priority", "status", "category")
    search_fields = ("name", "store")


admin.site.register(ExternalLink)
admin.site.register(Collaborator)
admin.site.register(ShareLink)
