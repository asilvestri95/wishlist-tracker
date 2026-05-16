from django import forms
from .models import Wishlist, Item, ExternalLink, Collaborator, ShareLink, Role


INPUT_BASE = (
    "w-full rounded-md border-0 bg-zinc-800 px-3 py-2 text-sm text-zinc-100 "
    "ring-1 ring-inset ring-zinc-700 placeholder:text-zinc-500 "
    "focus:ring-2 focus:ring-inset focus:ring-emerald-500"
)


def _styled(field, extra=""):
    field.widget.attrs.setdefault("class", f"{INPUT_BASE} {extra}".strip())
    return field


class WishlistForm(forms.ModelForm):
    class Meta:
        model = Wishlist
        fields = ["name", "description", "occasion", "event_date", "surprise_mode"]
        widgets = {
            "event_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault(
                    "class", "h-4 w-4 rounded border-zinc-600 bg-zinc-800 text-emerald-500"
                )
            else:
                _styled(field)


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["name", "store", "price", "priority", "category", "size", "url", "notes", "status"]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            _styled(field)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("category") != "clothing":
            cleaned["size"] = ""
        return cleaned


class ExternalLinkForm(forms.ModelForm):
    class Meta:
        model = ExternalLink
        fields = ["label", "url"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            _styled(f)


class CollaboratorInviteForm(forms.Form):
    email = forms.EmailField()
    role = forms.ChoiceField(choices=Role.choices, initial=Role.VIEWER)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            _styled(f)


class ShareLinkForm(forms.Form):
    role = forms.ChoiceField(choices=Role.choices, initial=Role.VIEWER)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _styled(self.fields["role"])
