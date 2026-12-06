from pathlib import Path

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction

from .models import Profile

AVATAR_TYPES = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
AVATAR_HELP = "PNG, JPEG или WebP. До 2 МБ."


class BootstrapForm:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if not widget.is_hidden and not isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-control")


class AvatarField(forms.ImageField):
    def __init__(self, label, **kwargs):
        super().__init__(label=label, required=False, help_text=AVATAR_HELP, **kwargs)
        self.widget.attrs["accept"] = "image/png,image/jpeg,image/webp"

    def to_python(self, data):
        if data and data.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Размер файла превышает 2 МБ.", code="size")
        image = super().to_python(data)
        if image and AVATAR_TYPES.get(Path(image.name).suffix.lower()) != image.image.format:
            raise forms.ValidationError("Загрузите файл PNG, JPEG или WebP с соответствующим расширением.", code="format")
        return image


class LoginForm(BootstrapForm, AuthenticationForm):
    pass


class SignupForm(BootstrapForm, UserCreationForm):
    email = forms.EmailField(
        label="Электронная почта", max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    nick = forms.CharField(label="Никнейм", max_length=80, widget=forms.TextInput(attrs={"autocomplete": "nickname"}))
    avatar = AvatarField(label="Аватар")

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email", "nick", "password1", "password2", "avatar")

    def save(self):
        try:
            with transaction.atomic():
                user = super().save()
                Profile.objects.create(user=user, nick=self.cleaned_data["nick"], avatar=self.cleaned_data["avatar"])
        except IntegrityError:
            if User.objects.filter(username=self.cleaned_data["username"]).exists():
                self.add_error("username", "Пользователь с таким логином уже существует.")
                return None
            raise
        return user


class ProfileForm(BootstrapForm, forms.ModelForm):
    email = forms.EmailField(
        label="Электронная почта", max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    avatar = AvatarField(label="Новый аватар")

    class Meta:
        model = Profile
        fields = ("email", "nick", "avatar")
        widgets = {"nick": forms.TextInput(attrs={"autocomplete": "nickname"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.user_id:
            self.initial.setdefault("email", self.instance.user.email)
        self.previous_avatar = self.instance.avatar.name

    @transaction.atomic
    def save(self):
        profile = super().save()
        profile.user.email = self.cleaned_data["email"]
        profile.user.save(update_fields=["email"])
        if self.previous_avatar and self.previous_avatar != profile.avatar.name:
            transaction.on_commit(lambda: profile.avatar.storage.delete(self.previous_avatar), robust=True)
        return profile
