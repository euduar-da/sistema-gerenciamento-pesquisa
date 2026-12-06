"""Tratamento de erros compartilhado pelas APIs.

Mantém o mesmo formato da API de usuários: {"mensagem": "..."}.
"""
from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response


def resposta_erro(mensagem, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({"mensagem": str(mensagem)}, status=codigo)


def mensagem_django(erro, rotulos=None):
    """Primeira mensagem de um ValidationError do Django."""
    if hasattr(erro, "error_dict"):
        campo, mensagens = next(iter(erro.message_dict.items()))
        rotulo = (rotulos or {}).get(campo)
        return f"{rotulo}: {mensagens[0]}" if rotulo else mensagens[0]

    return erro.messages[0]


def mensagem_serializer(erros, rotulos=None):
    """Primeira mensagem de erro de um serializer do DRF."""
    campo, mensagens = next(iter(erros.items()))

    if campo == "non_field_errors":
        return str(mensagens[0])

    rotulo = (rotulos or {}).get(campo, campo)
    return f"{rotulo}: {mensagens[0]}"


class TratamentoErrosMixin:
    """Converte as exceções dos services em respostas HTTP.

    - ValidationError do Django  -> 400
    - PermissionDenied do Django -> 403 (mantém a mensagem do service)
    - Http404                    -> 404
    """

    rotulos = {}

    def handle_exception(self, exc):
        if isinstance(exc, DjangoValidationError):
            return resposta_erro(mensagem_django(exc, self.rotulos))

        if isinstance(exc, PermissionDenied):
            return resposta_erro(
                str(exc) or "Você não tem permissão para realizar "
                            "esta operação.",
                status.HTTP_403_FORBIDDEN
            )

        if isinstance(exc, Http404):
            return resposta_erro(
                "Não encontrado.",
                status.HTTP_404_NOT_FOUND
            )

        return super().handle_exception(exc)