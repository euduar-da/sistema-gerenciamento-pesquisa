from pathlib import PurePosixPath

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.entregas.enums import TipoItem
from apps.entregas.models import ItemEntrega
from apps.projetos.models import MembroEquipe
from apps.projetos.services import ProjetoService

from .services import DashboardService


class HomeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        participacoes = (
            MembroEquipe.objects.filter(usuario=request.user, ativo=True)
            .select_related("projeto")
            .order_by("-projeto_id")
        )

        return Response([
            {
                "id": membro.projeto_id,
                "titulo": membro.projeto.titulo,
                "resumo": membro.projeto.resumo,
                "status": membro.projeto.get_status_display(),
                "papel": membro.get_papel_display(),
                "pode_gerenciar": membro.is_coordenador(),
            }
            for membro in participacoes
        ])


class PainelProjetoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, projeto_id):
        projetos = ProjetoService.listar_projetos_do_usuario(request.user)
        projeto = get_object_or_404(projetos, pk=projeto_id)

        resumo = DashboardService.resumo_projeto(projeto, request.user)
        resumo["minhas_pendencias"] = DashboardService.minhas_pendencias(
            projeto, request.user
        )

        return Response(resumo)


class ArquivoEntregaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, item_id):
        projetos = ProjetoService.listar_projetos_do_usuario(request.user)
        item = get_object_or_404(
            ItemEntrega,
            pk=item_id,
            tipo=TipoItem.ARQUIVO,
            entrega__atividade__projeto__in=projetos,
        )

        try:
            arquivo = item.arquivo.open("rb")
        except FileNotFoundError as erro:
            raise Http404("Arquivo indisponível.") from erro

        return FileResponse(
            arquivo,
            as_attachment=True,
            filename=PurePosixPath(item.arquivo.name).name,
        )