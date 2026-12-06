from rest_framework import serializers

from apps.projetos.permissions import pode_cadastrar_projeto

from .models import Usuario



class UsuarioSerializer(serializers.ModelSerializer):
    pode_cadastrar_projeto = serializers.SerializerMethodField()

    def get_pode_cadastrar_projeto(self, usuario) -> bool:
        return pode_cadastrar_projeto(usuario)

    class Meta:
        model = Usuario
        fields = ("id", "nome", "email", "pode_cadastrar_projeto")
        read_only_fields = fields

class PerfilSerializer(serializers.ModelSerializer):
    cpf = serializers.CharField(required=False)

    class Meta:
        model = Usuario
        fields = (
            "id",
            "nome",
            "email",
            "cpf",
            "link_lattes",
            "titulacao",
            "instituicao_origem",
        )
        read_only_fields = ("id", "email")


def _texto(**opcoes):
    return serializers.CharField(
        error_messages={
            "required": "Preencha este campo.",
            "blank": "Preencha este campo.",
        },
        **opcoes
    )


class EntrarSerializer(serializers.Serializer):
    email = _texto()
    senha = _texto(trim_whitespace=False)


class CadastroSerializer(serializers.Serializer):
    nome = _texto()
    email = _texto()
    cpf = _texto()
    link_lattes = _texto()
    titulacao = serializers.CharField(required=False, allow_blank=True)
    instituicao_origem = serializers.CharField(
        required=False,
        allow_blank=True
    )
    password1 = _texto(trim_whitespace=False)
    password2 = _texto(trim_whitespace=False)