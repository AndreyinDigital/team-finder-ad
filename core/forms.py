import re
from urllib.parse import urlparse

from django import forms
from django.contrib.auth import authenticate, password_validation

from .models import Project, User


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"]).lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email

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
        self.user = authenticate(email=data.get("email", "").lower(), password=data.get("password"))
        if not self.user:
            raise forms.ValidationError("Неверный адрес электронной почты или пароль.")
        return data


def validate_github(value):
    if value and (urlparse(value).hostname or "").lower() not in ("github.com", "www.github.com"):
        raise forms.ValidationError("Укажите ссылку на github.com.")
    return value


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("avatar", "name", "surname", "email", "about", "phone", "github_url")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not phone:
            return phone
        if not re.fullmatch(r"(?:8|\+7)\d{10}", phone):
            raise forms.ValidationError("Введите номер в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
        normalized = "+7" + phone[-10:]
        alternate = "8" + phone[-10:]
        if (
            User.objects.filter(phone__in=[normalized, alternate])
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("Этот номер уже используется.")
        return normalized

    def clean_github_url(self):
        return validate_github(self.cleaned_data["github_url"])


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")

    def clean_github_url(self):
        return validate_github(self.cleaned_data["github_url"])
