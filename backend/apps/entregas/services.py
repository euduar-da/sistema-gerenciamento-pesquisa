from django.core.exceptions import ValidationError
from django.db import transaction

from apps.atividades.enums import StatusAtividade
from apps.atividades.services import AtividadeService

from .enums import Decisao
from .models import Entrega, Avaliacao


class EntregaService:

    @classmethod
    @transaction.atomic
    def avaliar_entrega(cls, entrega, usuario, decisao, parecer=""):
        """RF09: o coordenador aprova ou solicita ajustes.

        Cria a avaliação e atualiza o status da atividade na mesma
        transação: aprovar conclui a atividade; solicitar ajustes
        devolve a atividade ao responsável (Em andamento).
        """
        atividade = AtividadeService._bloquear_atividade(
            entrega.atividade
        )

        coordenador = AtividadeService._validar_coordenador(
            atividade.projeto,
            usuario
        )

        entrega = Entrega.objects.select_for_update().get(
            pk=entrega.pk
        )

        if decisao not in Decisao.values:
            raise ValidationError("Decisão inválida.")

        if atividade.status != StatusAtividade.EM_REVISAO:
            raise ValidationError(
                "A atividade não está em revisão."
            )

        if Avaliacao.objects.filter(entrega=entrega).exists():
            raise ValidationError(
                "Esta entrega já foi avaliada."
            )

        ultima = atividade.entregas.order_by(
            "-data_hora_envio", "-pk"
        ).first()

        if ultima.pk != entrega.pk:
            raise ValidationError(
                "Somente a entrega mais recente pode ser avaliada."
            )

        avaliacao = Avaliacao(
            entrega=entrega,
            avaliador=coordenador,
            decisao=decisao,
            parecer=(parecer or "").strip()
        )

        avaliacao.full_clean()
        avaliacao.save()

        if avaliacao.is_aprovada():
            atividade.concluir(coordenador)
        else:
            atividade.solicitar_ajustes(coordenador)

        atividade.save(update_fields=["status"])

        return avaliacao
