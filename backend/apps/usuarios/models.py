from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db.models.functions import Lower

from .managers import UsuarioManager


class Usuario(AbstractUser):

    username = None
    first_name = None
    last_name = None

    nome = models.CharField(max_length=150)

    email = models.EmailField(unique=True)

    # RN10: CPF obrigatório e único por usuário.
    # Armazenado apenas com os 11 dígitos, para que o mesmo CPF
    # não seja aceito duas vezes em formatos diferentes.
    cpf = models.CharField(
        max_length=11,
        unique=True,
        validators=[
            RegexValidator(
                r"^\d{11}$",
                "Informe o CPF com 11 dígitos, apenas números."
            )
        ]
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

    REQUIRED_FIELDS = ["nome", "cpf", "link_lattes"]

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