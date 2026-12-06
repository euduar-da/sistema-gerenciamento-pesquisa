from django.shortcuts import render

from django.contrib.auth import login, logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    CadastroSerializer,
    EntrarSerializer,
    PerfilSerializer,
    UsuarioSerializer,
)
from .services import CredenciaisInvalidas, UsuarioService

ROTULOS = {
    "nome": "Nome",
    "email": "E-mail",
    "cpf": "CPF",
    "link_lattes": "Link do Lattes",
    "titulacao": "Titulação",
    "instituicao_origem": "Instituição de origem",
    "password1": "Senha",
    "password2": "Confirmação da senha",
    "senha": "Senha",
}


def _erro(mensagem, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({"mensagem": mensagem}, status=codigo)


def _mensagem_django(erro):
    if hasattr(erro, "error_dict"):
        campo, mensagens = next(iter(erro.message_dict.items()))
        rotulo = ROTULOS.get(campo)
        return f"{rotulo}: {mensagens[0]}" if rotulo else mensagens[0]

    return erro.messages[0]


def _mensagem_serializer(erros):
    campo, mensagens = next(iter(erros.items()))
    rotulo = ROTULOS.get(campo, campo)
    return f"{rotulo}: {mensagens[0]}"


class SessaoView(APIView):

    permission_classes = [AllowAny]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        usuario = None

        if request.user.is_authenticated:
            usuario = UsuarioSerializer(request.user).data

        return Response({"usuario": usuario})


class EntrarView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=EntrarSerializer,
        responses={200: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        serializer = EntrarSerializer(data=request.data)

        if not serializer.is_valid():
            return _erro(_mensagem_serializer(serializer.errors))

        try:
            usuario = UsuarioService.autenticar(
                request,
                serializer.validated_data["email"],
                serializer.validated_data["senha"]
            )
        except CredenciaisInvalidas:
            return _erro(
                "E-mail ou senha inválidos.",
                status.HTTP_401_UNAUTHORIZED
            )

        login(request, usuario)

        return Response({"usuario": UsuarioSerializer(usuario).data})


class CadastroView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=CadastroSerializer,
        responses={201: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        serializer = CadastroSerializer(data=request.data)

        if not serializer.is_valid():
            return _erro(_mensagem_serializer(serializer.errors))

        try:
            usuario = UsuarioService.cadastrar(serializer.validated_data)
        except DjangoValidationError as erro:
            return _erro(_mensagem_django(erro))

        return Response(
            {"usuario": UsuarioSerializer(usuario).data},
            status=status.HTTP_201_CREATED
        )


class SairView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PerfilView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=PerfilSerializer)
    def get(self, request):
        return Response(PerfilSerializer(request.user).data)

    @extend_schema(
        request=PerfilSerializer,
        responses={200: PerfilSerializer, 400: OpenApiTypes.OBJECT}
    )
    def patch(self, request):
        serializer = PerfilSerializer(
            request.user,
            data=request.data,
            partial=True
        )

        if not serializer.is_valid():
            return _erro(_mensagem_serializer(serializer.errors))

        try:
            usuario = UsuarioService.editar_perfil(
                request.user,
                dict(serializer.validated_data)
            )
        except DjangoValidationError as erro:
            return _erro(_mensagem_django(erro))

        return Response(PerfilSerializer(usuario).data)