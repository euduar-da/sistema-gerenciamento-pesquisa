import re

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import Usuario


class CredenciaisInvalidas(Exception):
    """E-mail ou senha incorretos (ou conta inativa)."""


class UsuarioService:

    CAMPOS_CADASTRO = (
        "nome",
        "email",
        "cpf",
        "link_lattes",
        "titulacao",
        "instituicao_origem",
    )

    CAMPOS_PERFIL = (
        "nome",
        "cpf",
        "link_lattes",
        "titulacao",
        "instituicao_origem",
    )

    # Métodos auxiliares

    @staticmethod
    def _normalizar_cpf(valor):
        return re.sub(r"\D", "", valor or "")

    @classmethod
    def _limpar(cls, dados):
        limpos = {}

        for campo, valor in dados.items():
            valor = (valor or "").strip()

            if campo == "cpf":
                valor = cls._normalizar_cpf(valor)
            elif campo == "email":
                valor = valor.lower()

            limpos[campo] = valor

        return limpos

    # Cadastro (RF01)

    @classmethod
    @transaction.atomic
    def cadastrar(cls, dados):
        senha = dados.get("password1") or ""
        confirmacao = dados.get("password2") or ""

        if senha != confirmacao:
            raise ValidationError(
                "A confirmação precisa ser igual à senha."
            )

        campos = cls._limpar({
            campo: dados.get(campo, "")
            for campo in cls.CAMPOS_CADASTRO
        })

        if Usuario.objects.filter(email__iexact=campos["email"]).exists():
            raise ValidationError(
                "Já existe uma conta com este e-mail."
            )

        if campos["cpf"] and Usuario.objects.filter(
            cpf=campos["cpf"]
        ).exists():
            raise ValidationError(
                "Já existe uma conta com este CPF."
            )

        usuario = Usuario(**campos)
        usuario.full_clean(exclude=["password"])
        validate_password(senha, usuario)

        try:
            with transaction.atomic():
                return Usuario.objects.create_user(
                    password=senha,
                    **campos
                )
        except IntegrityError:
            raise ValidationError(
                "Já existe uma conta com este e-mail ou CPF."
            )

    # Autenticação

    @staticmethod
    def autenticar(request, email, senha):
        usuario = authenticate(
            request,
            email=(email or "").strip().lower(),
            password=senha or ""
        )

        if usuario is None:
            raise CredenciaisInvalidas()

        return usuario

    # Perfil

    @classmethod
    @transaction.atomic
    def editar_perfil(cls, usuario, dados):
        if set(dados) - set(cls.CAMPOS_PERFIL):
            raise ValidationError(
                "Foram informados campos não permitidos."
            )

        campos = cls._limpar(dados)

        if "cpf" in campos and Usuario.objects.filter(
            cpf=campos["cpf"]
        ).exclude(pk=usuario.pk).exists():
            raise ValidationError(
                "Já existe uma conta com este CPF."
            )

        for campo, valor in campos.items():
            setattr(usuario, campo, valor)

        usuario.full_clean(exclude=["password"])

        if campos:
            usuario.save(update_fields=list(campos))

        return usuario