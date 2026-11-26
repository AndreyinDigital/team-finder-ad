from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email обязателен")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if not extra["is_staff"] or not extra["is_superuser"]:
            raise ValueError("Суперпользователю нужны права администратора")
        return self.create_user(email, password, **extra)


class Skill(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=150)
    surname = models.CharField("Фамилия", max_length=150)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True)
    about = models.TextField("О себе", blank=True)
    phone = models.CharField("Телефон", max_length=40, blank=True)
    github_url = models.URLField("GitHub", blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name="users")
    date_joined = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ("name", "surname")

    def __str__(self):
        return self.email


class Project(models.Model):
    name = models.CharField("Название", max_length=200)
    description = models.TextField("Описание", blank=True)
    github_url = models.URLField("GitHub", blank=True)
    status = models.CharField(
        "Статус", max_length=10, choices=[("open", "Открыт"), ("closed", "Закрыт")], default="open"
    )
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_projects")
    participants = models.ManyToManyField(User, related_name="participating_projects", blank=True)
    favorites = models.ManyToManyField(User, related_name="favorites", blank=True)
    skills = models.ManyToManyField(Skill, related_name="projects", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-pk")

    def __str__(self):
        return self.name
