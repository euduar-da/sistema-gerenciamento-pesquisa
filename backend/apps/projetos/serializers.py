from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.settings import api_settings

from .models import Projeto
from .services import ProjetoService


class ProjetoCriacaoSerializer(serializers.ModelSerializer):

    class Meta:
        model = Projeto
        fields = (
            "id",
            *ProjetoService.CAMPOS_EDITAVEIS,
            "status",
        )
        read_only_fields = ("id", "status")

    def create(self, validated_data):
        usuario = validated_data.pop("usuario")

        try:
            return ProjetoService.criar_projeto(usuario, validated_data)
        except DjangoValidationError as erro:
            chave_geral = api_settings.NON_FIELD_ERRORS_KEY

            if hasattr(erro, "error_dict"):
                erros = erro.message_dict
                if "__all__" in erros:
                    erros[chave_geral] = erros.pop("__all__")
            else:
                erros = {chave_geral: erro.messages}

            raise serializers.ValidationError(erros) from erro