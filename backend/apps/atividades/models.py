from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

from .enums import StatusAtividade, Prioridade


class Atividade(models.Model):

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

    responsaveis = models.ManyToManyField(
        "projetos.MembroEquipe",
        related_name="atividades_responsavel"
    )

    def is_atrasada(self):
        return (
            self.prazo < timezone.localdate()
            and self.status != StatusAtividade.CONCLUIDA
        )

    @property
    def atrasada(self):
        return self.is_atrasada()

    def is_responsavel(self, membro):
        return (
            membro.ativo
            and membro.projeto_id == self.projeto_id
            and self.responsaveis.filter(
                pk=membro.pk,
                ativo=True
            ).exists()
        )

    def atribuir_responsavel(self, membro):
        if not membro.ativo:
            raise ValidationError(
                "O participante não está ativo no projeto."
            )

        if membro.projeto_id != self.projeto_id:
            raise ValidationError(
                "O responsável deve pertencer ao mesmo projeto."
            )

        self.responsaveis.add(membro)

    def remover_responsavel(self, membro):
        if not self.responsaveis.filter(pk=membro.pk).exists():
            raise ValidationError(
                "O participante não é responsável pela atividade."
            )

        if self.responsaveis.filter(ativo=True).count() <= 1:
            raise ValidationError(
                "A atividade deve possuir pelo menos "
                "um responsável ativo."
            )

        self.responsaveis.remove(membro)

    def atualizar_status(self, novo_status, membro):
        if not self.is_responsavel(membro):
            raise ValidationError(
                "Somente os responsáveis podem atualizar "
                "o status da atividade."
            )

        if (
            self.status != StatusAtividade.PENDENTE
            or novo_status != StatusAtividade.EM_ANDAMENTO
        ):
            raise ValidationError(
                "Transição de status não permitida."
            )

        self.status = novo_status

    def marcar_em_revisao(self):
        if self.status != StatusAtividade.EM_ANDAMENTO:
            raise ValidationError(
                "A atividade deve estar em andamento."
            )

        self.status = StatusAtividade.EM_REVISAO

    def concluir(self):
        if self.status != StatusAtividade.EM_REVISAO:
            raise ValidationError(
                "A atividade deve estar em revisão."
            )

        self.status = StatusAtividade.CONCLUIDA

    def solicitar_ajustes(self):
        if self.status != StatusAtividade.EM_REVISAO:
            raise ValidationError(
                "A atividade deve estar em revisão."
            )

        self.status = StatusAtividade.EM_ANDAMENTO

    def __str__(self):
        return self.titulo