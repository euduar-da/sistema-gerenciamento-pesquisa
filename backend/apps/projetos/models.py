from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError

from .enums import PapelEquipe, StatusProjeto


class Projeto(models.Model):

    titulo = models.CharField(max_length=255)

    resumo = models.TextField()

    objetivos = models.TextField()

    data_inicio = models.DateField()

    data_prevista_termino = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=StatusProjeto.choices,
        default=StatusProjeto.ATIVO
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    data_prevista_termino__gte=models.F(
                        "data_inicio"
                    )
                ),
                name="projeto_periodo_valido"
            )
        ]

    def clean(self):
        super().clean()

        if (
            self.data_inicio
            and self.data_prevista_termino
            and self.data_prevista_termino < self.data_inicio
        ):
            raise ValidationError({
                "data_prevista_termino":
                    "A data de término não pode ser anterior "
                    "à data de início."
            })

    def encerrar(self):
        self.status = StatusProjeto.ENCERRADO

    def contar_coordenadores(self):
        return self.membros.filter(
            papel=PapelEquipe.COORDENADOR,
            ativo=True
        ).count()

    def calcular_progresso(self):
        from apps.atividades.enums import StatusAtividade

        total = self.atividades.count()

        if total == 0:
            return 0.0

        concluidas = self.atividades.filter(
            status=StatusAtividade.CONCLUIDA
        ).count()

        return (concluidas / total) * 100

    @property
    def percentual_progresso(self):
        return self.calcular_progresso()

    def __str__(self):
        return self.titulo


class MembroEquipe(models.Model):

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="participacoes"
    )

    projeto = models.ForeignKey(
        Projeto,
        on_delete=models.CASCADE,
        related_name="membros"
    )

    papel = models.CharField(
        max_length=20,
        choices=PapelEquipe.choices
    )

    ativo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "projeto"],
                name="membro_unico_por_projeto"
            )
        ]

    def is_coordenador(self):
        return (
            self.ativo
            and self.papel == PapelEquipe.COORDENADOR
        )

    def _eh_ultimo_coordenador(self):
        """True se este membro é o único coordenador ativo do projeto."""
        return (
            self.pk is not None
            and self.projeto.membros.filter(
                pk=self.pk,
                papel=PapelEquipe.COORDENADOR,
                ativo=True
            ).exists()
            and self.projeto.contar_coordenadores() <= 1
        )

    def save(self, *args, **kwargs):
        # RN03: impede perder o último coordenador por rebaixamento
        # ou desativação (ativo=False), mesmo fora do alterar_papel().
        if self._eh_ultimo_coordenador() and not self.is_coordenador():
            raise ValidationError(
                "O projeto deve ter pelo menos um coordenador ativo."
            )

        super().save(*args, **kwargs)

    def inativar(self):
        # RN11: a remoção do projeto é feita por inativação,
        # preservando o histórico de entregas e avaliações.
        # O save() já impede inativar o último coordenador (RN03).
        self.ativo = False
        self.save(update_fields=["ativo"])

    def delete(self, *args, **kwargs):
        # RN11: participantes não são excluídos, apenas inativados.
        raise ValidationError(
            "Participantes não podem ser excluídos. "
            "Use a inativação."
        )

    def alterar_papel(self, novo_papel):
        if novo_papel not in PapelEquipe.values:
            raise ValidationError("Papel inválido.")

        if (
            self.is_coordenador()
            and novo_papel != PapelEquipe.COORDENADOR
            and self.projeto.contar_coordenadores() <= 1
        ):
            raise ValidationError(
                "Não é possível rebaixar o último "
                "coordenador do projeto."
            )

        self.papel = novo_papel

    def __str__(self):
        return (
            f"{self.usuario.nome} - "
            f"{self.projeto.titulo} "
            f"({self.get_papel_display()})"
        )