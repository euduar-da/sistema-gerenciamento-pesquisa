from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
import json

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.atividades.models import Atividade
from apps.atividades.services import AtividadeService

from .enums import TipoItem
from .models import Entrega, ItemEntrega
from .serializers import AvaliarEntregaSerializer, EntregaSerializer
from .services import EntregaService


def _erro(mensagem, codigo=status.HTTP_400_BAD_REQUEST):
    # Mesmo formato de erro usado no app de usuários.
    return Response({"mensagem": mensagem}, status=codigo)


def _mensagem_django(erro):
    if hasattr(erro, "error_dict"):
        _, mensagens = next(iter(erro.message_dict.items()))
        return mensagens[0]

    return erro.messages[0]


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


def _ler_links(valor):
    # Aceita uma lista ou um texto JSON (multipart):
    # [{"nome": "Repositório", "endereco": "https://..."}]
    if valor in (None, ""):
        return []

    if isinstance(valor, str):
        try:
            valor = json.loads(valor)
        except json.JSONDecodeError as erro:
            raise DjangoValidationError("Formato dos links inválido.") from erro

    if not isinstance(valor, list) or not all(
        isinstance(link, dict) for link in valor
    ):
        raise DjangoValidationError("Formato dos links inválido.")

    return valor


def _montar_itens(arquivos, links):
    # Cria os itens ainda não salvos; o AtividadeService os valida e salva.
    itens = []

    for arquivo in arquivos:
        itens.append(ItemEntrega(
            tipo=TipoItem.ARQUIVO,
            nome=arquivo.name[:255],
            arquivo=arquivo,
        ))

    for link in links:
        endereco = str(link.get("endereco") or "").strip()
        nome = str(link.get("nome") or "").strip() or endereco

        itens.append(ItemEntrega(
            tipo=TipoItem.LINK,
            nome=nome[:255],
            endereco=endereco,
        ))

    return itens


class EntregaListView(ListAPIView):
    """GET  /api/entregas/?atividade=<id>  lista as entregas
    POST /api/entregas/                  RF08: submete uma entrega

    POST (multipart/form-data):
      atividade  id da atividade
      descricao  o que foi realizado
      arquivos   um ou mais arquivos (campo repetido)
      links      texto JSON: [{"nome": "...", "endereco": "https://..."}]
    """

    permission_classes = [IsAuthenticated]
    serializer_class = EntregaSerializer
    filterset_fields = ["atividade"]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return _entregas_do_usuario(self.request.user).order_by(
            "-data_hora_envio", "-pk"
        )

    def post(self, request):
        try:
            atividade_id = int(request.data.get("atividade"))
        except (TypeError, ValueError):
            return _erro("Informe a atividade.")

        atividade = get_object_or_404(
            Atividade.objects.filter(
                projeto__membros__usuario=request.user,
                projeto__membros__ativo=True,
            ).distinct(),
            pk=atividade_id
        )

        try:
            itens = _montar_itens(
                request.FILES.getlist("arquivos"),
                _ler_links(request.data.get("links")),
            )

            entrega = AtividadeService.submeter_entrega(
                atividade,
                request.user,
                request.data.get("descricao") or "",
                itens,
            )
        except PermissionDenied as erro:
            return _erro(str(erro), status.HTTP_403_FORBIDDEN)
        except DjangoValidationError as erro:
            return _erro(_mensagem_django(erro))

        entrega = _entregas_do_usuario(request.user).get(pk=entrega.pk)

        return Response(
            EntregaSerializer(entrega).data,
            status=status.HTTP_201_CREATED
        )


class AvaliarEntregaView(APIView):
    """RF09: POST /api/entregas/<id>/avaliar/
    corpo: {"decisao": "APROVADA" | "AJUSTES_SOLICITADOS", "parecer": "..."}"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        entrega = get_object_or_404(
            _entregas_do_usuario(request.user),
            pk=pk
        )

        serializer = AvaliarEntregaSerializer(data=request.data)

        if not serializer.is_valid():
            _, mensagens = next(iter(serializer.errors.items()))
            return _erro(mensagens[0])

        try:
            EntregaService.avaliar_entrega(
                entrega,
                request.user,
                serializer.validated_data["decisao"],
                serializer.validated_data["parecer"],
            )
        except PermissionDenied as erro:
            return _erro(str(erro), status.HTTP_403_FORBIDDEN)
        except DjangoValidationError as erro:
            return _erro(_mensagem_django(erro))

        entrega = _entregas_do_usuario(request.user).get(pk=pk)

        return Response(EntregaSerializer(entrega).data)
