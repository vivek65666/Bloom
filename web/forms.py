"""Forms used by the BLOOM storefront."""

from django import forms
from django.contrib.auth.models import User

from .models import UserProfile


def _bootstrap(fields, placeholders=None):
    """Apply Bootstrap 4 classes (and optional placeholders) to widgets."""
    placeholders = placeholders or {}
    for name, field in fields.items():
        css = field.widget.attrs.get("class", "")
        field.widget.attrs["class"] = f"{css} form-control".strip()
        if name in placeholders:
            field.widget.attrs["placeholder"] = placeholders[name]


class LoginForm(forms.Form):
    """Username / password pair used by both the user and admin login pages."""

    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap(self.fields, {"username": "Username", "password": "Password"})


class RegisterForm(forms.ModelForm):
    """Self-service sign up: creates the `User` (the profile follows via signal)."""

    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    phone = forms.CharField(max_length=20, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap(self.fields)

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") != cleaned.get("confirm_password"):
            self.add_error("confirm_password", "The two passwords do not match.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.save()
        # `ensure_user_profile` already created the row; fill in the extras.
        UserProfile.objects.filter(user=user).update(
            phone=self.cleaned_data.get("phone", ""),
            address=self.cleaned_data.get("address", ""),
        )
        return user


class ProfileForm(forms.ModelForm):
    """Editable part of the user profile page."""

    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=False)

    class Meta:
        model = UserProfile
        fields = ["phone", "address", "city", "postal_code"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap(self.fields)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email

    def save(self, commit=True):
        profile = super().save(commit=commit)
        user = profile.user
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        user.email = self.cleaned_data.get("email", "")
        if commit:
            user.save(update_fields=["first_name", "last_name", "email"])
        return profile


class CheckoutForm(forms.Form):
    """Shipping details collected before an `Order` is created."""

    shipping_address = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap(self.fields, {"shipping_address": "Street, city, postal code"})
