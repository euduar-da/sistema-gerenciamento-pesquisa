from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models.functions import Lower

from .managers import UsuarioManager


class Usuario(AbstractUser):

    username = None
    first_name = None
    last_name = None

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

    instituicao_origem = models.CharField(
        max_length=200,
        blank=True
    )

    link_lattes = models.URLField()

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = ["nome", "link_lattes"]

    objects = UsuarioManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="usuario_email_unique_ci"
            )
        ]

    def get_full_name(self):
        return self.nome

    def get_short_name(self):
        return self.nome.split()[0] if self.nome else ""

    def __str__(self):
        return self.nome