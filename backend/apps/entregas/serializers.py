from django.urls import reverse
from rest_framework import serializers

from .enums import Decisao, TipoItem
from .models import Avaliacao, Entrega, ItemEntrega


class ItemEntregaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ItemEntrega
        fields = ("id", "tipo", "nome", "url")

    def get_url(self, item):
        # Arquivos são baixados pela rota protegida do dashboard.
        if item.tipo == TipoItem.ARQUIVO:
            return reverse("dashboard-arquivo", kwargs={"item_id": item.pk})

        return item.endereco


class AvaliacaoSerializer(serializers.ModelSerializer):
    avaliador = serializers.CharField(
        source="avaliador.usuario.nome",
        read_only=True
    )
    decisao_display = serializers.CharField(
        source="get_decisao_display",
        read_only=True
    )

    class Meta:
        model = Avaliacao
        fields = (
            "id",
            "decisao",
            "decisao_display",
            "parecer",
            "avaliador",
            "data_hora",
        )


class EntregaSerializer(serializers.ModelSerializer):
    enviada_por = serializers.CharField(
        source="enviada_por.usuario.nome",
        read_only=True
    )
    itens = ItemEntregaSerializer(many=True, read_only=True)
    avaliacao = serializers.SerializerMethodField()

    class Meta:
        model = Entrega
        fields = (
            "id",
            "atividade",
            "descricao",
            "data_hora_envio",
            "enviada_por",
            "itens",
            "avaliacao",
        )

    def get_avaliacao(self, entrega):
        avaliacao = getattr(entrega, "avaliacao", None)
        return AvaliacaoSerializer(avaliacao).data if avaliacao else None


class AvaliarEntregaSerializer(serializers.Serializer):
    """RF09: dados enviados pelo coordenador."""

    decisao = serializers.ChoiceField(
        choices=Decisao.choices,
        error_messages={
            "required": "Informe a decisão.",
            "invalid_choice": "Decisão inválida.",
        }
    )
    parecer = serializers.CharField(
        required=False,
        allow_blank=True,
        default=""
    )


class SubmeterEntregaSerializer(serializers.Serializer):
    """RF08: dados enviados pelo responsável (multipart/form-data).

    - atividade: id da atividade
    - descricao: texto da entrega
    - arquivos: um ou mais arquivos (repita o campo para cada arquivo)
    - links: um ou mais endereços (repita o campo para cada link)

    A regra "pelo menos 1 item" (RN06) fica no model/service.
    """

    atividade = serializers.IntegerField(
        error_messages={
            "required": "Preencha este campo.",
            "invalid": "Atividade inválida.",
        }
    )
    descricao = serializers.CharField(
        required=False,
        allow_blank=True,
        default=""
    )
    arquivos = serializers.ListField(
        child=serializers.FileField(
            allow_empty_file=False,
            error_messages={
                "empty": "O arquivo enviado está vazio.",
                "invalid": "Arquivo inválido.",
            }
        ),
        required=False,
        default=list
    )
    links = serializers.ListField(
        child=serializers.URLField(
            max_length=1000,
            error_messages={"invalid": "Informe um link válido."}
        ),
        required=False,
        default=list
    )
