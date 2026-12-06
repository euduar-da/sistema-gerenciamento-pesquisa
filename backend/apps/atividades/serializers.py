from contextlib import contextmanager

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework.settings import api_settings

from apps.projetos.models import MembroEquipe

from .enums import StatusAtividade
from .models import Atividade
from .services import AtividadeService


def _detalhes_do_erro(erro):
    chave_geral = api_settings.NON_FIELD_ERRORS_KEY

    if hasattr(erro, "error_dict"):
        detalhes = erro.message_dict

        if "__all__" in detalhes:
            detalhes[chave_geral] = detalhes.pop("__all__")

        return detalhes

    return {chave_geral: erro.messages}


@contextmanager
def erros_de_dominio():

    try:
        yield
    except DjangoValidationError as erro:
        raise serializers.ValidationError(
            _detalhes_do_erro(erro)
        ) from erro


def atividades_do_projeto(projeto_id):
    return (
        Atividade.objects
        .filter(projeto_id=projeto_id)
        .select_related("projeto")
        .prefetch_related("responsaveis__usuario")
        .order_by("prazo", "id")
    )


class ResponsavelSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source="usuario.nome", read_only=True)
    email = serializers.EmailField(source="usuario.email", read_only=True)

    class Meta:
        model = MembroEquipe
        fields = ("id", "nome", "email", "papel", "ativo")
        read_only_fields = fields


class AtividadeSerializer(serializers.ModelSerializer):
    responsaveis = ResponsavelSerializer(many=True, read_only=True)

    responsaveis_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        write_only=True,
        allow_empty=False
    )

    atrasada = serializers.BooleanField(read_only=True)

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True
    )

    prioridade_display = serializers.CharField(
        source="get_prioridade_display",
        read_only=True
    )

    # Ajudam o front a decidir quais botões mostrar.
    sou_coordenador = serializers.SerializerMethodField()
    sou_responsavel = serializers.SerializerMethodField()

    class Meta:
        model = Atividade
        fields = (
            "id",
            *Atividade.CAMPOS_EDITAVEIS,
            "prioridade_display",
            "status",
            "status_display",
            "atrasada",
            "responsaveis",
            "responsaveis_ids",
            "sou_coordenador",
            "sou_responsavel",
        )
        read_only_fields = ("id", "status")

    def _meu_membro(self, atividade):
        # Participação ativa do usuário logado no projeto da atividade.
        # Fica guardada no contexto para não repetir a consulta.
        request = self.context.get("request")

        if request is None or not request.user.is_authenticated:
            return None

        cache = self.context.setdefault("_meus_membros", {})

        if atividade.projeto_id not in cache:
            cache[atividade.projeto_id] = MembroEquipe.objects.filter(
                projeto_id=atividade.projeto_id,
                usuario=request.user,
                ativo=True
            ).first()

        return cache[atividade.projeto_id]

    def get_sou_coordenador(self, atividade) -> bool:
        membro = self._meu_membro(atividade)
        return bool(membro and membro.is_coordenador())

    def get_sou_responsavel(self, atividade) -> bool:
        membro = self._meu_membro(atividade)

        if membro is None:
            return False

        # Usa os responsáveis já carregados (prefetch).
        return any(
            responsavel.pk == membro.pk and responsavel.ativo
            for responsavel in atividade.responsaveis.all()
        )

    def validate_responsaveis_ids(self, ids):
        projeto = self.context["projeto"]

        ids = list(dict.fromkeys(ids))

        membros = {
            membro.pk: membro
            for membro in MembroEquipe.objects.filter(
                pk__in=ids,
                projeto=projeto
            )
        }

        invalidos = [pk for pk in ids if pk not in membros]

        if invalidos:
            raise serializers.ValidationError(
                "Participante(s) inexistente(s) neste projeto: "
                + ", ".join(str(pk) for pk in invalidos)
                + "."
            )

        return [membros[pk] for pk in ids]

    def create(self, validated_data):
        responsaveis = validated_data.pop("responsaveis_ids")
        projeto = self.context["projeto"]
        usuario = self.context["request"].user

        with erros_de_dominio():
            atividade = AtividadeService.criar_atividade(
                projeto,
                usuario,
                validated_data,
                responsaveis
            )

        return atividades_do_projeto(projeto.pk).get(pk=atividade.pk)

    def update(self, instance, validated_data):
        novos_responsaveis = validated_data.pop("responsaveis_ids", None)
        usuario = self.context["request"].user

        with erros_de_dominio(), transaction.atomic():
            atividade = instance

            if validated_data:
                atividade = AtividadeService.editar_atividade(
                    atividade,
                    usuario,
                    validated_data
                )

            if novos_responsaveis is not None:
                self._sincronizar_responsaveis(
                    atividade,
                    usuario,
                    novos_responsaveis
                )

        return atividades_do_projeto(instance.projeto_id).get(
            pk=instance.pk
        )

    @staticmethod
    def _sincronizar_responsaveis(atividade, usuario, novos):
        atuais = set(
            atividade.responsaveis.values_list("pk", flat=True)
        )
        desejados = {membro.pk for membro in novos}

        for membro in novos:
            if membro.pk not in atuais:
                AtividadeService.atribuir_responsavel(
                    atividade,
                    usuario,
                    membro
                )

        for membro in MembroEquipe.objects.filter(
            pk__in=atuais - desejados
        ):
            AtividadeService.remover_responsavel(
                atividade,
                usuario,
                membro
            )


class AtualizarStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=StatusAtividade.choices)
