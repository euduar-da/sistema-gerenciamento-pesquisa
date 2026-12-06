from rest_framework import serializers

from apps.usuarios.serializers import UsuarioSerializer

from .enums import PapelEquipe
from .models import MembroEquipe, Projeto


def _texto(**opcoes):
    return serializers.CharField(
        error_messages={
            "required": "Preencha este campo.",
            "blank": "Preencha este campo.",
        },
        **opcoes
    )


def _data():
    return serializers.DateField(
        error_messages={
            "required": "Preencha este campo.",
            "null": "Preencha este campo.",
            "invalid": "Informe uma data válida (AAAA-MM-DD).",
        }
    )


def _papel(**opcoes):
    return serializers.ChoiceField(
        choices=PapelEquipe.choices,
        error_messages={
            "required": "Preencha este campo.",
            "invalid_choice": "Papel inválido. Use COORDENADOR ou MEMBRO.",
        },
        **opcoes
    )


# ----------------------------------------------------------------------
# Leitura
# ----------------------------------------------------------------------

class ProjetoSerializer(serializers.ModelSerializer):
    percentual_progresso = serializers.SerializerMethodField()
    meu_papel = serializers.SerializerMethodField()

    class Meta:
        model = Projeto
        fields = (
            "id",
            "titulo",
            "resumo",
            "objetivos",
            "data_inicio",
            "data_prevista_termino",
            "status",
            "percentual_progresso",
            "meu_papel",
        )
        read_only_fields = fields

    def get_percentual_progresso(self, projeto) -> float:
        # RN09: percentual de atividades concluídas.
        return round(projeto.percentual_progresso, 1)

    def get_meu_papel(self, projeto) -> str | None:
        # Papel do usuário logado neste projeto (None se não participa).
        papeis = self.context.get("papeis", {})
        return papeis.get(projeto.pk)


class MembroSerializer(serializers.ModelSerializer):
    usuario = UsuarioSerializer(read_only=True)

    class Meta:
        model = MembroEquipe
        fields = ("id", "usuario", "papel", "ativo")
        read_only_fields = fields


# ----------------------------------------------------------------------
# Entrada
# ----------------------------------------------------------------------

class ProjetoEntradaSerializer(serializers.Serializer):
    # Não inclui "status": ele só muda por "encerrar".
    titulo = _texto(max_length=255)
    resumo = _texto()
    objetivos = _texto()
    data_inicio = _data()
    data_prevista_termino = _data()


class MembroEntradaSerializer(serializers.Serializer):
    email = _texto()
    papel = _papel(required=False, default=PapelEquipe.MEMBRO)


class MembroPapelSerializer(serializers.Serializer):
    papel = _papel()