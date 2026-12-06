from django.db import models
from django.core.exceptions import ValidationError

from .enums import Decisao, TipoItem


class Entrega(models.Model):

    atividade = models.ForeignKey(
        "atividades.Atividade",
        on_delete=models.CASCADE,
        related_name="entregas"
    )

    enviada_por = models.ForeignKey(
        "projetos.MembroEquipe",
        on_delete=models.RESTRICT,
        related_name="entregas_enviadas"
    )

    descricao = models.TextField()

    data_hora_envio = models.DateTimeField(
        auto_now_add=True
    )

    def adicionar_item(self, item):
        item.entrega = self
        item.full_clean()
        item.save()

    def validar(self):
        return bool(
            self.pk
            and self.descricao.strip()
            and self.itens.exists()
        )

    def clean(self):
        super().clean()

        if not self.descricao.strip():
            raise ValidationError({
                "descricao": "A descrição é obrigatória."
            })

        if (
            self._state.adding
            and self.atividade_id
            and self.enviada_por_id
            and not self.atividade.is_responsavel(
                self.enviada_por
            )
        ):
            raise ValidationError({
                "enviada_por":
                    "Somente um responsável pode submeter a entrega."
            })

    def __str__(self):
        return f"Entrega - {self.atividade.titulo}"


class ItemEntrega(models.Model):

    entrega = models.ForeignKey(
        Entrega,
        on_delete=models.CASCADE,
        related_name="itens"
    )

    tipo = models.CharField(
        max_length=10,
        choices=TipoItem.choices
    )

    nome = models.CharField(max_length=255)

    endereco = models.URLField(
        max_length=1000,
        blank=True
    )

    arquivo = models.FileField(
        upload_to="entregas/%Y/%m/",
        max_length=500,
        blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    (
                        models.Q(tipo=TipoItem.ARQUIVO)
                        & ~models.Q(arquivo="")
                        & models.Q(endereco="")
                    )
                    |
                    (
                        models.Q(tipo=TipoItem.LINK)
                        & ~models.Q(endereco="")
                        & models.Q(arquivo="")
                    )
                ),
                name="item_entrega_conteudo_valido"
            )
        ]

    def clean(self):
        super().clean()

        if self.tipo == TipoItem.ARQUIVO:
            if not self.arquivo or self.endereco:
                raise ValidationError(
                    "Um item do tipo arquivo deve possuir "
                    "um arquivo e não um link."
                )

        elif self.tipo == TipoItem.LINK:
            if not self.endereco.strip() or self.arquivo:
                raise ValidationError(
                    "Um item do tipo link deve possuir "
                    "um endereço e não um arquivo."
                )

    def __str__(self):
        return self.nome


class Avaliacao(models.Model):

    entrega = models.OneToOneField(
        Entrega,
        on_delete=models.CASCADE,
        related_name="avaliacao"
    )

    avaliador = models.ForeignKey(
        "projetos.MembroEquipe",
        on_delete=models.RESTRICT,
        related_name="avaliacoes_realizadas"
    )

    decisao = models.CharField(
        max_length=25,
        choices=Decisao.choices
    )

    parecer = models.TextField(blank=True)

    data_hora = models.DateTimeField(
        auto_now_add=True
    )

    def clean(self):
        super().clean()

        if (
            self.decisao == Decisao.AJUSTES_SOLICITADOS
            and not self.parecer.strip()
        ):
            raise ValidationError({
                "parecer":
                    "O parecer é obrigatório ao solicitar ajustes."
            })

        if (
            self._state.adding
            and self.avaliador_id
            and self.entrega_id
        ):
            if not self.avaliador.is_coordenador():
                raise ValidationError(
                    "Somente coordenadores podem avaliar entregas."
                )

            projeto_id = self.entrega.atividade.projeto_id

            if self.avaliador.projeto_id != projeto_id:
                raise ValidationError(
                    "O avaliador deve coordenar o projeto "
                    "da respectiva atividade."
                )

    def is_aprovada(self):
        return self.decisao == Decisao.APROVADA

    def __str__(self):
        return (
            f"Avaliação da entrega {self.entrega_id} - "
            f"{self.get_decisao_display()}"
        )