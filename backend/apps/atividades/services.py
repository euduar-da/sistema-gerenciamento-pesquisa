
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction

from apps.projetos.models import Projeto, MembroEquipe
from apps.projetos.enums import PapelEquipe

from .models import Atividade


class AtividadeService:

    CAMPOS_EDITAVEIS = Atividade.CAMPOS_EDITAVEIS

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
    def _validar_coordenador(cls, projeto, usuario):
        membro = cls._obter_membro(projeto, usuario)

        if membro.papel != PapelEquipe.COORDENADOR:
            raise PermissionDenied(
                "Somente coordenadores podem realizar "
                "esta operação."
            )

        return membro

    @staticmethod
    def _bloquear_atividade(atividade):
        # Bloqueia o projeto e a atividade durante a operação.
        Projeto.objects.select_for_update().get(
            pk=atividade.projeto_id
        )

        return Atividade.objects.select_for_update().get(
            pk=atividade.pk
        )

    @classmethod
    @transaction.atomic
    def criar_atividade(cls, projeto, usuario, dados, responsaveis):
        projeto = Projeto.objects.select_for_update().get(
            pk=projeto.pk
        )

        cls._validar_coordenador(projeto, usuario)

        if set(dados) - set(cls.CAMPOS_EDITAVEIS):
            raise ValidationError(
                "Foram informados campos não permitidos."
            )

        atividade = Atividade(
            projeto=projeto,
            **dados
        )

        atividade.full_clean()
        atividade.save()

        for membro in responsaveis:
            atividade.atribuir_responsavel(membro)

        atividade.validar_responsaveis()

        return atividade

  
    @classmethod
    @transaction.atomic
    def editar_atividade(cls, atividade, usuario, dados):
        atividade = cls._bloquear_atividade(atividade)

        cls._validar_coordenador(
            atividade.projeto,
            usuario
        )

        atividade.editar(**dados)
        atividade.validar_responsaveis()
        atividade.save()

        return atividade

    @classmethod
    @transaction.atomic
    def excluir_atividade(cls, atividade, usuario):
        atividade = cls._bloquear_atividade(atividade)

        cls._validar_coordenador(
            atividade.projeto,
            usuario
        )

        atividade.delete()

    @classmethod
    @transaction.atomic
    def atribuir_responsavel(cls, atividade, usuario, membro):
        atividade = cls._bloquear_atividade(atividade)

        cls._validar_coordenador(
            atividade.projeto,
            usuario
        )

        membro = MembroEquipe.objects.get(pk=membro.pk)

        atividade.atribuir_responsavel(membro)
        atividade.validar_responsaveis()

        return atividade

    @classmethod
    @transaction.atomic
    def remover_responsavel(cls, atividade, usuario, membro):
        atividade = cls._bloquear_atividade(atividade)

        cls._validar_coordenador(
            atividade.projeto,
            usuario
        )

        atividade.remover_responsavel(membro)
        atividade.validar_responsaveis()

        return atividade

    @classmethod
    @transaction.atomic
    def atualizar_status(cls, atividade, usuario, novo_status):
        atividade = cls._bloquear_atividade(atividade)

        membro = cls._obter_membro(
            atividade.projeto,
            usuario
        )

        atividade.atualizar_status(
            novo_status,
            membro
        )

        atividade.save(update_fields=["status"])

        return atividade

    @classmethod
    @transaction.atomic
    def submeter_entrega(cls, atividade, usuario, descricao, itens):
        atividade = cls._bloquear_atividade(atividade)

        membro = cls._obter_membro(
            atividade.projeto,
            usuario
        )

        entrega = atividade.submeter_entrega(
            descricao=descricao,
            itens=itens,
            membro=membro
        )

        atividade.save(update_fields=["status"])

        return entrega  