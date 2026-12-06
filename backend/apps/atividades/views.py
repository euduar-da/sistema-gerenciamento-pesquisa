from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comum.erros import (
    TratamentoErrosMixin,
    mensagem_serializer,
    resposta_erro,
)
from apps.projetos.models import MembroEquipe
from apps.projetos.services import ProjetoService

from .enums import StatusAtividade
from .filters import AtividadeFilter
from .models import Atividade
from .serializers import AtividadeEntradaSerializer, AtividadeSerializer
from .services import AtividadeService

ROTULOS = {
    "projeto": "Projeto",
    "titulo": "Título",
    "descricao": "Descrição",
    "prazo": "Prazo",
    "prioridade": "Prioridade",
    "criterio_aceitacao": "Critério de aceitação",
    "responsaveis": "Responsáveis",
}


def _atividades_do_usuario(usuario):
    # Só atividades de projetos em que o usuário é participante ativo.
    # Quem não participa recebe 404, sem saber que a atividade existe.
    return (
        Atividade.objects.filter(
            projeto__membros__usuario=usuario,
            projeto__membros__ativo=True,
        )
        .select_related("projeto")
        .prefetch_related("responsaveis__usuario")
        .distinct()
        .order_by("prazo", "pk")
    )


def _contexto(request):
    return {
        "request": request,
        "membros": {
            membro.projeto_id: membro
            for membro in MembroEquipe.objects.filter(
                usuario=request.user,
                ativo=True,
            )
        },
    }


def _atividade_json(request, pk):
    atividade = _atividades_do_usuario(request.user).get(pk=pk)
    return AtividadeSerializer(atividade, context=_contexto(request)).data


def _membros_por_id(projeto, ids):
    """Converte ids de MembroEquipe do projeto em objetos.

    Retorna (membros, mensagem_de_erro).
    """
    ids = list(dict.fromkeys(ids))

    membros = {
        membro.pk: membro
        for membro in MembroEquipe.objects.filter(
            pk__in=ids,
            projeto=projeto
        )
    }

    if len(membros) != len(ids):
        return None, "Responsáveis: participante inexistente neste projeto."

    return [membros[pk] for pk in ids], None


class AtividadeListaView(TratamentoErrosMixin, ListAPIView):
    """GET  /api/atividades/?projeto=&status=&responsavel=&prazo_de=
                            &prazo_ate=&atrasada=   (RF10)
    POST /api/atividades/                           (RF06 - criar)
    """

    rotulos = ROTULOS
    permission_classes = [IsAuthenticated]
    serializer_class = AtividadeSerializer
    filterset_class = AtividadeFilter
    queryset = Atividade.objects.none()  # só para a documentação (Swagger)

    def get_queryset(self):
        return _atividades_do_usuario(self.request.user)

    def get_serializer_context(self):
        return _contexto(self.request)

    @extend_schema(
        request=AtividadeEntradaSerializer,
        responses={
            201: AtividadeSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def post(self, request):
        serializer = AtividadeEntradaSerializer(data=request.data)

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        dados = dict(serializer.validated_data)
        projeto_id = dados.pop("projeto", None)
        ids = dados.pop("responsaveis")

        if projeto_id is None:
            return resposta_erro("Projeto: Preencha este campo.")

        projeto = get_object_or_404(
            ProjetoService.listar_projetos_do_usuario(request.user),
            pk=projeto_id
        )

        # RN01: confere o coordenador antes de validar os responsáveis.
        AtividadeService._validar_coordenador(projeto, request.user)

        responsaveis, erro = _membros_por_id(projeto, ids)

        if erro:
            return resposta_erro(erro)

        atividade = AtividadeService.criar_atividade(
            projeto,
            request.user,
            dados,
            responsaveis
        )

        return Response(
            _atividade_json(request, atividade.pk),
            status=status.HTTP_201_CREATED
        )


class AtividadeDetalheView(TratamentoErrosMixin, APIView):
    """GET    /api/atividades/<id>/   consultar
    PATCH  /api/atividades/<id>/   editar (RF06), inclusive responsáveis
    DELETE /api/atividades/<id>/   excluir (RF06)
    """

    rotulos = ROTULOS

    @extend_schema(responses={200: AtividadeSerializer, 404: OpenApiTypes.OBJECT})
    def get(self, request, pk):
        get_object_or_404(_atividades_do_usuario(request.user), pk=pk)
        return Response(_atividade_json(request, pk))

    @extend_schema(
        request=AtividadeEntradaSerializer,
        responses={
            200: AtividadeSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def patch(self, request, pk):
        atividade = get_object_or_404(
            _atividades_do_usuario(request.user),
            pk=pk
        )

        AtividadeService._validar_coordenador(
            atividade.projeto,
            request.user
        )

        serializer = AtividadeEntradaSerializer(
            data=request.data,
            partial=True
        )

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        dados = dict(serializer.validated_data)
        dados.pop("projeto", None)  # a atividade não muda de projeto
        ids = dados.pop("responsaveis", None)

        novos = None

        if ids is not None:
            novos, erro = _membros_por_id(atividade.projeto, ids)

            if erro:
                return resposta_erro(erro)

        # Tudo ou nada: se alguma regra falhar, nada é salvo.
        with transaction.atomic():
            if dados:
                atividade = AtividadeService.editar_atividade(
                    atividade,
                    request.user,
                    dados
                )

            if novos is not None:
                self._trocar_responsaveis(atividade, request.user, novos)

        return Response(_atividade_json(request, pk))

    @staticmethod
    def _trocar_responsaveis(atividade, usuario, novos):
        atuais = set(atividade.responsaveis.values_list("pk", flat=True))
        desejados = {membro.pk for membro in novos}

        # Primeiro adiciona, depois remove: assim a atividade nunca
        # fica sem responsável ativo no meio da troca.
        for membro in novos:
            if membro.pk not in atuais:
                AtividadeService.atribuir_responsavel(
                    atividade,
                    usuario,
                    membro
                )

        for membro in MembroEquipe.objects.filter(pk__in=atuais - desejados):
            AtividadeService.remover_responsavel(atividade, usuario, membro)

    @extend_schema(
        responses={
            204: None,
            403: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        }
    )
    def delete(self, request, pk):
        atividade = get_object_or_404(
            _atividades_do_usuario(request.user),
            pk=pk
        )

        AtividadeService.excluir_atividade(atividade, request.user)

        return Response(status=status.HTTP_204_NO_CONTENT)


class AtividadeIniciarView(TratamentoErrosMixin, APIView):
    """RF07: POST /api/atividades/<id>/iniciar/
    O responsável passa a atividade de PENDENTE para EM_ANDAMENTO.
    """

    @extend_schema(
        request=None,
        responses={
            200: AtividadeSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def post(self, request, pk):
        atividade = get_object_or_404(
            _atividades_do_usuario(request.user),
            pk=pk
        )

        AtividadeService.atualizar_status(
            atividade,
            request.user,
            StatusAtividade.EM_ANDAMENTO
        )

        return Response(_atividade_json(request, pk))
