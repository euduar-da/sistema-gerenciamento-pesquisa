from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction

from .enums import PapelEquipe, StatusProjeto
from .models import Projeto, MembroEquipe


class ProjetoService:

    CAMPOS_EDITAVEIS = (
        "titulo",
        "resumo",
        "objetivos",
        "data_inicio",
        "data_prevista_termino"
    )

    # ------------------------------------------------------------------
    # Métodos auxiliares
    # ------------------------------------------------------------------

    @staticmethod
    def _bloquear_projeto(projeto):
        # Bloqueia o projeto durante a operação (concorrência).
        return Projeto.objects.select_for_update().get(pk=projeto.pk)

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
        # RN01: somente coordenadores gerenciam o projeto e a equipe.
        membro = cls._obter_membro(projeto, usuario)

        if not membro.is_coordenador():
            raise PermissionDenied(
                "Somente coordenadores deste projeto podem "
                "realizar esta operação."
            )

        return membro

    @classmethod
    def _validar_campos(cls, dados):
        if set(dados) - set(cls.CAMPOS_EDITAVEIS):
            raise ValidationError(
                "Foram informados campos não permitidos."
            )

    @staticmethod
    def _obter_participante(projeto, membro):
        participante = MembroEquipe.objects.select_for_update().filter(
            pk=membro.pk,
            projeto=projeto
        ).first()

        if participante is None:
            raise ValidationError(
                "O participante não pertence a este projeto."
            )

        return participante

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------

    @staticmethod
    def listar_projetos_do_usuario(usuario):
        # Projetos em que o usuário é participante ativo.
        return Projeto.objects.filter(
            membros__usuario=usuario,
            membros__ativo=True
        ).distinct()

    @classmethod
    def obter_projeto(cls, projeto, usuario):
        # RF04 (consultar): apenas participantes ativos visualizam.
        cls._obter_membro(projeto, usuario)
        return projeto

    # ------------------------------------------------------------------
    # Projeto (RF03 / RF04)
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def criar_projeto(cls, usuario, dados):
        # RF03 + RN02: quem cria o projeto torna-se coordenador.
        cls._validar_campos(dados)

        projeto = Projeto(**dados)
        projeto.full_clean()
        projeto.save()

        coordenador = MembroEquipe(
            usuario=usuario,
            projeto=projeto,
            papel=PapelEquipe.COORDENADOR
        )
        coordenador.full_clean()
        coordenador.save()

        return projeto

    @classmethod
    @transaction.atomic
    def editar_projeto(cls, projeto, usuario, dados):
        projeto = cls._bloquear_projeto(projeto)
        cls._validar_coordenador(projeto, usuario)
        cls._validar_campos(dados)

        for campo, valor in dados.items():
            setattr(projeto, campo, valor)

        projeto.full_clean()

        # O prazo das atividades deve continuar dentro do
        # período do projeto após a alteração das datas.
        fora_do_periodo = projeto.atividades.exclude(
            prazo__range=(
                projeto.data_inicio,
                projeto.data_prevista_termino
            )
        ).exists()

        if fora_do_periodo:
            raise ValidationError(
                "Existem atividades com prazo fora do novo "
                "período do projeto."
            )

        projeto.save()

        return projeto

    @classmethod
    @transaction.atomic
    def encerrar_projeto(cls, projeto, usuario):
        projeto = cls._bloquear_projeto(projeto)
        cls._validar_coordenador(projeto, usuario)

        if projeto.status == StatusProjeto.ENCERRADO:
            raise ValidationError("O projeto já está encerrado.")

        projeto.encerrar()
        projeto.save(update_fields=["status"])

        return projeto

    @classmethod
    @transaction.atomic
    def excluir_projeto(cls, projeto, usuario):
        projeto = cls._bloquear_projeto(projeto)
        cls._validar_coordenador(projeto, usuario)

        # Remove em cascata membros, atividades, entregas e avaliações.
        projeto.delete()

    # ------------------------------------------------------------------
    # Equipe (RF05)
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def adicionar_membro(
        cls, projeto, usuario, novo_usuario,
        papel=PapelEquipe.MEMBRO
    ):
        projeto = cls._bloquear_projeto(projeto)
        cls._validar_coordenador(projeto, usuario)

        if papel not in PapelEquipe.values:
            raise ValidationError("Papel inválido.")

        existente = MembroEquipe.objects.select_for_update().filter(
            projeto=projeto,
            usuario=novo_usuario
        ).first()

        if existente is not None:
            if existente.ativo:
                raise ValidationError(
                    "O usuário já participa deste projeto."
                )

            # Participante inativado anteriormente: reativa,
            # preservando o histórico (participação única por projeto).
            existente.ativo = True
            existente.papel = papel
            existente.save(update_fields=["ativo", "papel"])

            return existente

        membro = MembroEquipe(
            projeto=projeto,
            usuario=novo_usuario,
            papel=papel
        )
        membro.full_clean()
        membro.save()

        return membro

    @classmethod
    @transaction.atomic
    def remover_membro(cls, projeto, usuario, membro):
        # RN11: a remoção é feita por inativação.
        from apps.atividades.enums import StatusAtividade

        projeto = cls._bloquear_projeto(projeto)
        cls._validar_coordenador(projeto, usuario)

        membro = cls._obter_participante(projeto, membro)

        if not membro.ativo:
            raise ValidationError("O participante já está inativo.")

        # Toda atividade não concluída deve continuar com
        # pelo menos um responsável ativo.
        atividades = membro.atividades_responsavel.exclude(
            status=StatusAtividade.CONCLUIDA
        )

        for atividade in atividades:
            possui_outro = atividade.responsaveis.filter(
                ativo=True
            ).exclude(pk=membro.pk).exists()

            if not possui_outro:
                raise ValidationError(
                    "O participante é o único responsável ativo pela "
                    f"atividade \"{atividade.titulo}\". Atribua outro "
                    "responsável antes de removê-lo."
                )

        # O save() do MembroEquipe impede inativar
        # o último coordenador (RN03).
        membro.inativar()

        return membro

    @classmethod
    @transaction.atomic
    def alterar_papel(cls, projeto, usuario, membro, novo_papel):
        projeto = cls._bloquear_projeto(projeto)
        cls._validar_coordenador(projeto, usuario)

        membro = cls._obter_participante(projeto, membro)

        if not membro.ativo:
            raise ValidationError(
                "Não é possível alterar o papel de um "
                "participante inativo."
            )

        # alterar_papel() impede rebaixar o último coordenador (RN03).
        membro.alterar_papel(novo_papel)
        membro.save(update_fields=["papel"])

        return membro
