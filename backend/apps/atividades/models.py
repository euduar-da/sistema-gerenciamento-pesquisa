
from django.db import models
from django.core.exceptions import ValidationError, PermissionDenied
from django.utils import timezone

from .enums import StatusAtividade, Prioridade


class Atividade(models.Model):

    CAMPOS_EDITAVEIS = (
        "titulo",
        "descricao",
        "prazo",
        "prioridade",
        "criterio_aceitacao"
    )

    projeto = models.ForeignKey(
        "projetos.Projeto",
        on_delete=models.CASCADE,
        related_name="atividades"
    )

    titulo = models.CharField(max_length=255)

    descricao = models.TextField()

    prazo = models.DateField()

    prioridade = models.CharField(
        max_length=10,
        choices=Prioridade.choices
    )

    criterio_aceitacao = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=StatusAtividade.choices,
        default=StatusAtividade.PENDENTE
    )

    # A existência de pelo menos um responsável ativo deve ser garantida pelo AtividadeService.
    responsaveis = models.ManyToManyField(
        "projetos.MembroEquipe",
        related_name="atividades_responsavel"
    )

    def clean(self):
        super().clean()

        if self.projeto_id and self.prazo:
            projeto = self.projeto

            if not (
                projeto.data_inicio
                <= self.prazo
                <= projeto.data_prevista_termino
            ):
                raise ValidationError({
                    "prazo":
                        "O prazo deve estar dentro do período do "
                        f"projeto ({projeto.data_inicio:%d/%m/%Y} "
                        f"a {projeto.data_prevista_termino:%d/%m/%Y})."
                })

    def is_atrasada(self):
        return (
            self.prazo < timezone.localdate()
            and self.status != StatusAtividade.CONCLUIDA
        )

    @property
    def atrasada(self):
        return self.is_atrasada()

    def is_responsavel(self, membro):
        if membro is None or membro.pk is None:
            return False

        return self.responsaveis.filter(
            pk=membro.pk,
            ativo=True,
            projeto_id=self.projeto_id
        ).exists()

    def validar_responsaveis(self):
        if not self.responsaveis.filter(
            ativo=True,
            projeto_id=self.projeto_id
        ).exists():
            raise ValidationError(
                "A atividade deve possuir pelo menos "
                "um responsável ativo."
            )

    def atribuir_responsavel(self, membro):
        from apps.projetos.models import MembroEquipe

        if membro is None or membro.pk is None:
            raise ValidationError(
                "O participante informado é inválido."
            )

        membro = MembroEquipe.objects.filter(
            pk=membro.pk,
            ativo=True,
            projeto_id=self.projeto_id
        ).first()

        if membro is None:
            raise ValidationError(
                "O responsável deve ser um participante "
                "ativo do mesmo projeto."
            )

        self.responsaveis.add(membro)

    def remover_responsavel(self, membro):
        if not self.responsaveis.filter(pk=membro.pk).exists():
            raise ValidationError(
                "O participante não é responsável pela atividade."
            )

        possui_outro_responsavel = (
            self.responsaveis
            .filter(
                ativo=True,
                projeto_id=self.projeto_id
            )
            .exclude(pk=membro.pk)
            .exists()
        )

        if not possui_outro_responsavel:
            raise ValidationError(
                "A atividade deve possuir pelo menos "
                "um responsável ativo."
            )

        self.responsaveis.remove(membro)

    def _validar_responsavel(self, membro):
        if not self.is_responsavel(membro):
            raise PermissionDenied(
                "Somente os responsáveis podem realizar "
                "esta operação."
            )

    def _validar_coordenador(self, membro):
        if (
            membro is None
            or not membro.ativo
            or membro.projeto_id != self.projeto_id
            or not membro.is_coordenador()
        ):
            raise PermissionDenied(
                "Somente coordenadores deste projeto "
                "podem realizar esta operação."
            )

    def _transicionar_status(self, status_atual, novo_status):
        if self.status != status_atual:
            raise ValidationError(
                "Transição de status não permitida."
            )

        self.status = novo_status

    def atualizar_status(self, novo_status, membro):
        self._validar_responsavel(membro)

        if novo_status != StatusAtividade.EM_ANDAMENTO:
            raise ValidationError(
                "O responsável não pode alterar "
                "diretamente para este status."
            )

        self._transicionar_status(
            StatusAtividade.PENDENTE,
            StatusAtividade.EM_ANDAMENTO
        )

    def marcar_em_revisao(self, membro):
        self._validar_responsavel(membro)

        self._transicionar_status(
            StatusAtividade.EM_ANDAMENTO,
            StatusAtividade.EM_REVISAO
        )

    def concluir(self, coordenador):
        self._validar_coordenador(coordenador)

        self._transicionar_status(
            StatusAtividade.EM_REVISAO,
            StatusAtividade.CONCLUIDA
        )

    def solicitar_ajustes(self, coordenador):
        self._validar_coordenador(coordenador)

        self._transicionar_status(
            StatusAtividade.EM_REVISAO,
            StatusAtividade.EM_ANDAMENTO
        )

    def editar(self, **dados):
        if set(dados) - set(self.CAMPOS_EDITAVEIS):
            raise ValidationError(
                "Foram informados campos não permitidos."
            )

        for campo, valor in dados.items():
            setattr(self, campo, valor)

        self.full_clean()

    def submeter_entrega(self, descricao, itens, membro):
        from apps.entregas.models import Entrega

        self._validar_responsavel(membro)

        if self.status != StatusAtividade.EM_ANDAMENTO:
            raise ValidationError(
                "A atividade deve estar em andamento."
            )

        if not descricao or not descricao.strip():
            raise ValidationError(
                "A descrição da entrega é obrigatória."
            )

        itens = list(itens or [])

        if not itens:
            raise ValidationError(
                "A entrega deve possuir pelo menos "
                "um arquivo ou link."
            )

        entrega = Entrega(
            atividade=self,
            enviada_por=membro,
            descricao=descricao.strip()
        )

        entrega.full_clean()
        entrega.save()

        for item in itens:
            if item.pk is not None:
                raise ValidationError(
                    "O item já foi cadastrado."
                )

            entrega.adicionar_item(item)

        if not entrega.validar():
            raise ValidationError(
                "A entrega possui informações inválidas."
            )

        self.marcar_em_revisao(membro)

        return entrega

    def __str__(self):
        return self.titulo
