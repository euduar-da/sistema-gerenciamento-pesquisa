from django.db import models
from django.contrib.auth.models import (
    AbstractUser,
    BaseUserManager,
)


class UsuarioManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("O e-mail é obrigatório.")

        email = self.normalize_email(email).lower()

        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        usuario = self.model(
            email=email,
            **extra_fields
        )

        usuario.set_password(password)
        usuario.save(using=self._db)

        return usuario

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("O superusuário deve ser staff.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError(
                "O superusuário deve ter is_superuser=True."
            )

        return self.create_user(
            email,
            password,
            **extra_fields
        )


class Usuario(AbstractUser):

    username = None

    nome = models.CharField(max_length=150)

    email = models.EmailField(unique=True)

    cpf = models.CharField(
        max_length=14,
        blank=True
    )

    titulacao = models.CharField(
        max_length=100,
        blank=True
    )

    instituicao = models.CharField(
        max_length=200,
        blank=True
    )

    lattes = models.URLField()

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = ["nome", "lattes"]

    objects = UsuarioManager()

    def __str__(self):
        return self.nome