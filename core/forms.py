from urllib.parse import urlparse

from django import forms
from django.contrib.auth import authenticate, password_validation

from .models import Project, Skill, User


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def clean(self):
        data = super().clean()
        if data.get("password"):
            password_validation.validate_password(
                data["password"],
                User(
                    email=data.get("email", ""),
                    name=data.get("name", ""),
                    surname=data.get("surname", ""),
                ),
            )
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        self.user = authenticate(
            email=data.get("email", "").lower(), password=data.get("password")
        )
        if not self.user:
            raise forms.ValidationError("Неверный адрес электронной почты или пароль.")
        return data


def validate_github(value):
    if value and (urlparse(value).hostname or "").lower() not in (
        "github.com",
        "www.github.com",
    ):
        raise forms.ValidationError("Укажите ссылку на github.com.")
    return value


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("avatar", "name", "surname", "email", "about", "phone", "github_url")

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if phone.startswith("8"):
            return "+7" + phone[1:]
        return phone

    def clean_github_url(self):
        return validate_github(self.cleaned_data["github_url"])


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")

    def clean_github_url(self):
        return validate_github(self.cleaned_data["github_url"])


class SkillNameForm(forms.Form):
    name = Skill._meta.get_field("name").formfield()

    def get_or_create_skill(self):
        name = self.cleaned_data["name"]
        skill, _ = Skill.objects.get_or_create(
            name__iexact=name, defaults={"name": name}
        )
        return skill
