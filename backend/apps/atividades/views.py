from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.generics import (
    GenericAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.response import Response

from apps.projetos.models import Projeto

from .filters import AtividadeFilter
from .models import Atividade
from .permissions import CoordenadorDoProjeto, ParticipanteAtivoDoProjeto
from .serializers import (
    AtividadeSerializer,
    AtualizarStatusSerializer,
    atividades_do_projeto,
    erros_de_dominio,
)
from .services import AtividadeService


class AtividadesDoProjetoMixin:

    serializer_class = AtividadeSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated(), ParticipanteAtivoDoProjeto()]

        return [IsAuthenticated(), CoordenadorDoProjeto()]

    def get_queryset(self):
        return atividades_do_projeto(self.kwargs.get("projeto_id"))

    def get_serializer_context(self):
        contexto = super().get_serializer_context()

        if "projeto_id" in self.kwargs:
            contexto["projeto"] = get_object_or_404(
                Projeto,
                pk=self.kwargs["projeto_id"]
            )

        return contexto


class AtividadeListaCriacaoView(
    AtividadesDoProjetoMixin,
    ListCreateAPIView
):
    # RF10: ?status=&prioridade=&responsavel=&prazo_de=&prazo_ate=&atrasada=
    filterset_class = AtividadeFilter


class AtividadeDetalheView(
    AtividadesDoProjetoMixin,
    RetrieveUpdateDestroyAPIView
):
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def perform_destroy(self, instance):
        with erros_de_dominio():
            AtividadeService.excluir_atividade(
                instance,
                self.request.user
            )


class AtividadeStatusView(GenericAPIView):

    serializer_class = AtualizarStatusSerializer
    permission_classes = [IsAuthenticated, ParticipanteAtivoDoProjeto]
    http_method_names = ["patch", "options"]

    @extend_schema(
        request=AtualizarStatusSerializer,
        responses=AtividadeSerializer
    )
    def patch(self, request, projeto_id, pk):
        atividade = get_object_or_404(
            Atividade,
            pk=pk,
            projeto_id=projeto_id
        )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with erros_de_dominio():
            AtividadeService.atualizar_status(
                atividade,
                request.user,
                serializer.validated_data["status"]
            )

        atividade = atividades_do_projeto(projeto_id).get(pk=pk)

        return Response(
            AtividadeSerializer(
                atividade,
                context={"request": request}
            ).data
        )
