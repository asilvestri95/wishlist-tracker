from django.urls import path
from . import views

app_name = "wishlists"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("lists/new/", views.list_create, name="create"),
    path("lists/<int:pk>/", views.list_detail, name="detail"),
    path("lists/<int:pk>/edit/", views.list_edit, name="edit"),
    path("lists/<int:pk>/delete/", views.list_delete, name="delete"),
    path("lists/<int:pk>/toggle-public/", views.list_toggle_public, name="toggle_public"),

    path("lists/<int:pk>/items/new/", views.item_create, name="item_create"),
    path("lists/<int:pk>/items/<int:item_id>/edit/", views.item_edit, name="item_edit"),
    path("lists/<int:pk>/items/<int:item_id>/delete/", views.item_delete, name="item_delete"),
    path("lists/<int:pk>/items/<int:item_id>/cycle-status/", views.item_cycle_status, name="item_cycle_status"),

    path("lists/<int:pk>/links/new/", views.external_link_create, name="link_create"),
    path("lists/<int:pk>/links/<int:link_id>/delete/", views.external_link_delete, name="link_delete"),

    path("lists/<int:pk>/share/", views.share_panel, name="share_panel"),
    path("lists/<int:pk>/collaborators/invite/", views.collaborator_invite, name="collab_invite"),
    path("lists/<int:pk>/collaborators/<int:collab_id>/remove/", views.collaborator_remove, name="collab_remove"),
    path("lists/<int:pk>/share-links/new/", views.share_link_create, name="sharelink_create"),
    path("lists/<int:pk>/share-links/<int:link_id>/revoke/", views.share_link_revoke, name="sharelink_revoke"),

    path("invite/<str:token>/", views.accept_invite, name="accept_invite"),
    path("share/<str:token>/", views.share_link_enter, name="share_link_enter"),
    path("public/<str:slug>/", views.public_view, name="public"),
]
