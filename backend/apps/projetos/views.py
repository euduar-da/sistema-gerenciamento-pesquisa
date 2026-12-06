from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comum.erros import (
    TratamentoErrosMixin,
    mensagem_serializer,
    resposta_erro,
)

from .models import MembroEquipe
from .serializers import (
    MembroEntradaSerializer,
    MembroPapelSerializer,
    MembroSerializer,
    ProjetoEntradaSerializer,
    ProjetoSerializer,
)
from .services import ProjetoService

Usuario = get_user_model()

ROTULOS = {
    "titulo": "Título",
    "resumo": "Resumo",
    "objetivos": "Objetivos",
    "data_inicio": "Data de início",
    "data_prevista_termino": "Data prevista de término",
    "email": "E-mail",
    "papel": "Papel",
}


def _projeto_do_usuario(request, projeto_id):
    # Só enxerga o projeto quem é participante ativo. Quem não
    # participa recebe 404, sem saber que o projeto existe.
    return get_object_or_404(
        ProjetoService.listar_projetos_do_usuario(request.user),
        pk=projeto_id
    )


def _contexto(request):
    papeis = dict(
        MembroEquipe.objects.filter(
            usuario=request.user,
            ativo=True
        ).values_list("projeto_id", "papel")
    )

    return {"papeis": papeis}


def _projeto_json(projeto, request):
    return ProjetoSerializer(projeto, context=_contexto(request)).data


class ProjetoListaView(TratamentoErrosMixin, APIView):
    rotulos = ROTULOS

    @extend_schema(responses=ProjetoSerializer(many=True))
    def get(self, request):
        # Projetos em que o usuário participa, com o papel dele em cada um.
        projetos = ProjetoService.listar_projetos_do_usuario(
            request.user
        ).order_by("-pk")

        return Response(
            ProjetoSerializer(
                projetos,
                many=True,
                context=_contexto(request)
            ).data
        )

    @extend_schema(
        request=ProjetoEntradaSerializer,
        responses={201: ProjetoSerializer, 400: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        # RF03 + RN02: quem cria o projeto torna-se coordenador.
        serializer = ProjetoEntradaSerializer(data=request.data)

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        projeto = ProjetoService.criar_projeto(
            request.user,
            dict(serializer.validated_data)
        )

        return Response(
            _projeto_json(projeto, request),
            status=status.HTTP_201_CREATED
        )


class ProjetoDetalheView(TratamentoErrosMixin, APIView):
    rotulos = ROTULOS

    @extend_schema(responses={200: ProjetoSerializer, 404: OpenApiTypes.OBJECT})
    def get(self, request, projeto_id):
        # RF04 (consultar): qualquer participante ativo.
        projeto = _projeto_do_usuario(request, projeto_id)

        return Response(_projeto_json(projeto, request))

    @extend_schema(
        request=ProjetoEntradaSerializer,
        responses={
            200: ProjetoSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def patch(self, request, projeto_id):
        # RF04 (editar) + RN01: só coordenador.
        projeto = _projeto_do_usuario(request, projeto_id)

        serializer = ProjetoEntradaSerializer(
            data=request.data,
            partial=True
        )

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        projeto = ProjetoService.editar_projeto(
            projeto,
            request.user,
            dict(serializer.validated_data)
        )

        return Response(_projeto_json(projeto, request))

    @extend_schema(
        responses={
            204: None,
            403: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        }
    )
    def delete(self, request, projeto_id):
        # RF04 (excluir) + RN01: só coordenador.
        projeto = _projeto_do_usuario(request, projeto_id)

        ProjetoService.excluir_projeto(projeto, request.user)

        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjetoEncerrarView(TratamentoErrosMixin, APIView):
    rotulos = ROTULOS

    @extend_schema(
        request=None,
        responses={
            200: ProjetoSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def post(self, request, projeto_id):
        # RF04 (encerrar) + RN01: só coordenador.
        projeto = _projeto_do_usuario(request, projeto_id)

        projeto = ProjetoService.encerrar_projeto(projeto, request.user)

        return Response(_projeto_json(projeto, request))


class MembroListaView(TratamentoErrosMixin, APIView):
    rotulos = ROTULOS

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "inclui_inativos",
                OpenApiTypes.BOOL,
                description="Use true para listar também os inativos."
            )
        ],
        responses=MembroSerializer(many=True)
    )
    def get(self, request, projeto_id):
        # Qualquer participante ativo vê a equipe e os papéis.
        projeto = _projeto_do_usuario(request, projeto_id)

        membros = projeto.membros.select_related("usuario").order_by("id")

        if request.query_params.get("inclui_inativos") != "true":
            membros = membros.filter(ativo=True)

        return Response(MembroSerializer(membros, many=True).data)

    @extend_schema(
        request=MembroEntradaSerializer,
        responses={
            201: MembroSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def post(self, request, projeto_id):
        # RF05 / UC04: adiciona pelo e-mail, com o papel escolhido.
        projeto = _projeto_do_usuario(request, projeto_id)

        # Confere o coordenador antes de procurar o e-mail, para não
        # revelar a quem não é coordenador quais e-mails existem.
        ProjetoService._validar_coordenador(projeto, request.user)

        serializer = MembroEntradaSerializer(data=request.data)

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        email = serializer.validated_data["email"].strip()

        novo_usuario = Usuario.objects.filter(email__iexact=email).first()

        if novo_usuario is None:
            return resposta_erro(
                "Não existe usuário cadastrado com este e-mail."
            )

        membro = ProjetoService.adicionar_membro(
            projeto,
            request.user,
            novo_usuario,
            serializer.validated_data["papel"]
        )

        return Response(
            MembroSerializer(membro).data,
            status=status.HTTP_201_CREATED
        )


class MembroDetalheView(TratamentoErrosMixin, APIView):
    rotulos = ROTULOS

    @staticmethod
    def _membro(projeto, membro_id):
        # O participante precisa pertencer ao projeto da URL.
        return get_object_or_404(
            projeto.membros.select_related("usuario"),
            pk=membro_id
        )

    @extend_schema(
        request=MembroPapelSerializer,
        responses={
            200: MembroSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def patch(self, request, projeto_id, membro_id):
        # RF05: define o papel (Coordenador ou Membro). RN03 no service.
        projeto = _projeto_do_usuario(request, projeto_id)
        membro = self._membro(projeto, membro_id)

        serializer = MembroPapelSerializer(data=request.data)

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        membro = ProjetoService.alterar_papel(
            projeto,
            request.user,
            membro,
            serializer.validated_data["papel"]
        )

        return Response(MembroSerializer(membro).data)

    @extend_schema(
        responses={
            204: None,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def delete(self, request, projeto_id, membro_id):
        # RF05 / UC05: a remoção é feita por inativação (RN11).
        projeto = _projeto_do_usuario(request, projeto_id)
        membro = self._membro(projeto, membro_id)

        ProjetoService.remover_membro(projeto, request.user, membro)

        return Response(status=status.HTTP_204_NO_CONTENT)