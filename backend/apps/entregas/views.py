from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.atividades.models import Atividade
from apps.atividades.services import AtividadeService
from apps.comum.erros import (
    TratamentoErrosMixin,
    mensagem_serializer,
    resposta_erro,
)

from .enums import TipoItem
from .models import Entrega, ItemEntrega
from .serializers import (
    AvaliarEntregaSerializer,
    EntregaSerializer,
    SubmeterEntregaSerializer,
)
from .services import EntregaService

ROTULOS = {
    "atividade": "Atividade",
    "descricao": "Descrição",
    "arquivos": "Arquivos",
    "links": "Links",
    "decisao": "Decisão",
    "parecer": "Parecer",
}


def _entregas_do_usuario(usuario):
    # Só entregas de projetos em que o usuário é participante ativo.
    return (
        Entrega.objects.filter(
            atividade__projeto__membros__usuario=usuario,
            atividade__projeto__membros__ativo=True,
        )
        .select_related(
            "enviada_por__usuario",
            "avaliacao__avaliador__usuario",
        )
        .prefetch_related("itens")
        .distinct()
    )


class EntregaListView(TratamentoErrosMixin, ListAPIView):
    """GET  /api/entregas/?atividade=<id>   histórico de entregas
    POST /api/entregas/                   RF08 - submeter entrega

    POST em multipart/form-data:
      atividade=<id>, descricao=..., arquivos=<arquivo> (repetível),
      links=<url> (repetível)
    """

    rotulos = ROTULOS
    permission_classes = [IsAuthenticated]
    serializer_class = EntregaSerializer
    filterset_fields = ["atividade"]
    queryset = Entrega.objects.none()  # só para a documentação (Swagger)
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return _entregas_do_usuario(self.request.user).order_by(
            "-data_hora_envio", "-pk"
        )

    @extend_schema(
        request={"multipart/form-data": SubmeterEntregaSerializer},
        responses={
            201: EntregaSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def post(self, request):
        serializer = SubmeterEntregaSerializer(data=request.data)

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        dados = serializer.validated_data

        atividade = get_object_or_404(
            Atividade.objects.filter(
                projeto__membros__usuario=request.user,
                projeto__membros__ativo=True,
            ).distinct(),
            pk=dados["atividade"]
        )

        # Itens ainda não salvos; o service salva tudo numa transação.
        itens = [
            ItemEntrega(
                tipo=TipoItem.ARQUIVO,
                nome=arquivo.name[:255],
                arquivo=arquivo
            )
            for arquivo in dados["arquivos"]
        ] + [
            ItemEntrega(
                tipo=TipoItem.LINK,
                nome=link[:255],
                endereco=link
            )
            for link in dados["links"]
        ]

        # RN05, RN06 e RN07 são verificadas no service/model.
        entrega = AtividadeService.submeter_entrega(
            atividade,
            request.user,
            dados["descricao"],
            itens
        )

        entrega = _entregas_do_usuario(request.user).get(pk=entrega.pk)

        return Response(
            EntregaSerializer(entrega).data,
            status=status.HTTP_201_CREATED
        )


class AvaliarEntregaView(TratamentoErrosMixin, APIView):
    """RF09: POST /api/entregas/<id>/avaliar/
    corpo: {"decisao": "APROVADA" | "AJUSTES_SOLICITADOS", "parecer": "..."}
    """

    rotulos = ROTULOS
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=AvaliarEntregaSerializer,
        responses={
            200: EntregaSerializer,
            400: OpenApiTypes.OBJECT,
            403: OpenApiTypes.OBJECT,
        }
    )
    def post(self, request, pk):
        entrega = get_object_or_404(
            _entregas_do_usuario(request.user),
            pk=pk
        )

        serializer = AvaliarEntregaSerializer(data=request.data)

        if not serializer.is_valid():
            return resposta_erro(
                mensagem_serializer(serializer.errors, ROTULOS)
            )

        EntregaService.avaliar_entrega(
            entrega,
            request.user,
            serializer.validated_data["decisao"],
            serializer.validated_data["parecer"],
        )

        entrega = _entregas_do_usuario(request.user).get(pk=pk)

        return Response(EntregaSerializer(entrega).data)
