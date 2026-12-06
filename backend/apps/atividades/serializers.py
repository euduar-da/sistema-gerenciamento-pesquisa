from rest_framework import serializers

from apps.projetos.models import MembroEquipe

from .enums import Prioridade
from .models import Atividade


def _texto(**opcoes):
    return serializers.CharField(
        error_messages={
            "required": "Preencha este campo.",
            "blank": "Preencha este campo.",
        },
        **opcoes
    )


# ----------------------------------------------------------------------
# Leitura
# ----------------------------------------------------------------------

class ResponsavelSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source="usuario.nome", read_only=True)

    class Meta:
        model = MembroEquipe
        fields = ("id", "nome", "ativo")


class AtividadeSerializer(serializers.ModelSerializer):
    """RF10: dados de uma atividade para consulta."""

    projeto_titulo = serializers.CharField(
        source="projeto.titulo",
        read_only=True
    )
    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True
    )
    prioridade_display = serializers.CharField(
        source="get_prioridade_display",
        read_only=True
    )
    atrasada = serializers.BooleanField(read_only=True)
    responsaveis = ResponsavelSerializer(many=True, read_only=True)
    sou_coordenador = serializers.SerializerMethodField()
    sou_responsavel = serializers.SerializerMethodField()

    class Meta:
        model = Atividade
        fields = (
            "id",
            "projeto",
            "projeto_titulo",
            "titulo",
            "descricao",
            "prazo",
            "prioridade",
            "prioridade_display",
            "criterio_aceitacao",
            "status",
            "status_display",
            "atrasada",
            "responsaveis",
            "sou_coordenador",
            "sou_responsavel",
        )
        read_only_fields = fields

    def _meu_membro(self, atividade):
        # A view envia em "membros" as participações ativas do usuário,
        # indexadas pelo id do projeto.
        return self.context.get("membros", {}).get(atividade.projeto_id)

    def get_sou_coordenador(self, atividade) -> bool:
        membro = self._meu_membro(atividade)
        return bool(membro and membro.is_coordenador())

    def get_sou_responsavel(self, atividade) -> bool:
        membro = self._meu_membro(atividade)

        if membro is None:
            return False

        # Usa os responsáveis já carregados (prefetch), sem nova consulta.
        return any(
            responsavel.pk == membro.pk and responsavel.ativo
            for responsavel in atividade.responsaveis.all()
        )


# ----------------------------------------------------------------------
# Entrada (RF06)
# ----------------------------------------------------------------------

class AtividadeEntradaSerializer(serializers.Serializer):
    """RF06: dados para criar ou editar uma atividade.

    "responsaveis" é a lista de ids de MembroEquipe do projeto.
    O "projeto" só é usado na criação.
    """

    projeto = serializers.IntegerField(
        required=False,
        error_messages={"invalid": "Projeto inválido."}
    )
    titulo = _texto(max_length=255)
    descricao = _texto()
    prazo = serializers.DateField(
        error_messages={
            "required": "Preencha este campo.",
            "null": "Preencha este campo.",
            "invalid": "Informe uma data válida (AAAA-MM-DD).",
        }
    )
    prioridade = serializers.ChoiceField(
        choices=Prioridade.choices,
        error_messages={
            "required": "Preencha este campo.",
            "invalid_choice": "Prioridade inválida. Use BAIXA, MEDIA "
                              "ou ALTA.",
        }
    )
    criterio_aceitacao = _texto()
    responsaveis = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
        error_messages={
            "required": "Escolha pelo menos um responsável.",
            "empty": "Escolha pelo menos um responsável.",
            "not_a_list": "Informe uma lista de responsáveis.",
        }
    )
