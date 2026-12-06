from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.utils import timezone
from django.urls import reverse

from apps.entregas.enums import TipoItem
from apps.atividades.enums import StatusAtividade
from apps.atividades.models import Atividade
from apps.entregas.models import Entrega
from apps.projetos.models import MembroEquipe


class DashboardService:
    """RF11: consultas do painel do projeto (somente leitura)."""

    @staticmethod
    def _obter_membro(projeto, usuario):
        membro = MembroEquipe.objects.filter(
            projeto=projeto,
            usuario=usuario,
            ativo=True
        ).first()

        if membro is None:
            raise PermissionDenied(
                "O usuário não é participante ativo do projeto."
            )

        return membro

    @classmethod
    def resumo_projeto(cls, projeto, usuario):
        cls._obter_membro(projeto, usuario)

        atividades = Atividade.objects.filter(projeto=projeto)

        # Quantidade de atividades por status (todos os status aparecem).
        por_status = {status: 0 for status in StatusAtividade.values}

        for linha in atividades.values("status").annotate(
            total=Count("id")
        ):
            por_status[linha["status"]] = linha["total"]

        # RN08: atrasada = prazo vencido e não concluída.
        atrasadas = atividades.filter(
            prazo__lt=timezone.localdate()
        ).exclude(
            status=StatusAtividade.CONCLUIDA
        ).order_by("prazo")

        return {
            # RN09: percentual de atividades concluídas.
            "percentual_progresso": round(
                projeto.percentual_progresso, 1
            ),
            "total_atividades": atividades.count(),
            "atividades_por_status": por_status,
            "atividades_atrasadas": list(
                atrasadas.values("id", "titulo", "prazo", "status")
            ),
            "historico_entregas": cls.historico_entregas(projeto),
        }

    @staticmethod
    def historico_entregas(projeto):
        entregas = (
            Entrega.objects.filter(atividade__projeto=projeto)
            .select_related("atividade", "enviada_por__usuario", "avaliacao")
            .prefetch_related("itens")
            .order_by("-data_hora_envio", "-pk")
        )

        historico = []

        for entrega in entregas:
            avaliacao = getattr(entrega, "avaliacao", None)

            itens = [
                {
                    "id": item.pk,
                    "nome": item.nome,
                    "url": (
                        reverse("dashboard-arquivo", kwargs={"item_id": item.pk})
                        if item.tipo == TipoItem.ARQUIVO
                        else item.endereco
                    ),
                }
                for item in entrega.itens.all()
            ]

            historico.append({
                "id": entrega.pk,
                "atividade": entrega.atividade.titulo,
                "enviada_por": entrega.enviada_por.usuario.nome,
                "data_hora_envio": entrega.data_hora_envio,
                "quantidade_itens": len(itens),
                "itens": itens,
                "decisao": avaliacao.decisao if avaliacao else None,
                "parecer": avaliacao.parecer if avaliacao else None,
            })

        return historico

    @classmethod
    def minhas_pendencias(cls, projeto, usuario):
        # Atividades não concluídas sob responsabilidade do usuário.
        membro = cls._obter_membro(projeto, usuario)

        pendentes = membro.atividades_responsavel.filter(
            projeto=projeto
        ).exclude(
            status=StatusAtividade.CONCLUIDA
        ).order_by("prazo")

        return list(
            pendentes.values("id", "titulo", "prazo", "status")
        )
