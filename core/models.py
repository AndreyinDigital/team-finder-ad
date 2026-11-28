from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower, Right

from .constants import (
    PHONE_MAX_LENGTH,
    PHONE_SUBSCRIBER_LENGTH,
    PROJECT_NAME_MAX_LENGTH,
    PROJECT_STATUS_MAX_LENGTH,
    SKILL_NAME_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
)


class UserManager(BaseUserManager):
    def get_by_natural_key(self, username):
        return self.get(email__iexact=username)

    async def aget_by_natural_key(self, username):
        return await self.aget(email__iexact=username)

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email обязателен")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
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
    name = models.CharField("Название", max_length=SKILL_NAME_MAX_LENGTH, unique=True)

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ("name",)
        constraints = (
            models.UniqueConstraint(Lower("name"), name="skill_name_ci_unique"),
        )

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=USER_NAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True)
    about = models.TextField("О себе", blank=True)
    phone = models.CharField(
        "Телефон",
        max_length=PHONE_MAX_LENGTH,
        blank=True,
        validators=[
            RegexValidator(
                rf"\A(?:8|\+7)[0-9]{{{PHONE_SUBSCRIBER_LENGTH}}}\Z",
                "Введите номер в формате 8XXXXXXXXXX или +7XXXXXXXXXX.",
            )
        ],
    )
    github_url = models.URLField("GitHub", blank=True)
    skills = models.ManyToManyField(
        Skill, verbose_name="Навыки", blank=True, related_name="users"
    )
    date_joined = models.DateTimeField("Дата регистрации", auto_now_add=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ в админку", default=False)
    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ("name", "surname")

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ("-date_joined", "-pk")
        constraints = (
            models.UniqueConstraint(
                Lower("email"),
                name="user_email_ci_unique",
                violation_error_message="Пользователь с таким email уже существует.",
            ),
            models.UniqueConstraint(
                Right("phone", PHONE_SUBSCRIBER_LENGTH),
                condition=~models.Q(phone=""),
                name="user_phone_unique",
                violation_error_message="Этот номер уже используется.",
            ),
        )

    def clean(self):
        super().clean()
        self.email = self.email.lower()

    def __str__(self):
        return self.email


class Project(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Открыт"
        CLOSED = "closed", "Закрыт"

    name = models.CharField("Название", max_length=PROJECT_NAME_MAX_LENGTH)
    description = models.TextField("Описание", blank=True)
    github_url = models.URLField("GitHub", blank=True)
    status = models.CharField(
        "Статус",
        max_length=PROJECT_STATUS_MAX_LENGTH,
        choices=Status.choices,
        default=Status.OPEN,
    )
    owner = models.ForeignKey(
        User,
        verbose_name="Автор",
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    participants = models.ManyToManyField(
        User,
        verbose_name="Участники",
        related_name="participating_projects",
        blank=True,
    )
    favorites = models.ManyToManyField(
        User, verbose_name="Добавили в избранное", related_name="favorites", blank=True
    )
    skills = models.ManyToManyField(
        Skill, verbose_name="Навыки", related_name="projects", blank=True
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ("-created_at", "-pk")

    @property
    def is_open(self):
        return self.status == self.Status.OPEN

    @property
    def is_closed(self):
        return self.status == self.Status.CLOSED

    def __str__(self):
        return self.name
