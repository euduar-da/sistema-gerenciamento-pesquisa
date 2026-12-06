import django_filters
from django.db.models import Q
from django.utils import timezone

from .enums import Prioridade, StatusAtividade
from .models import Atividade


class AtividadeFilter(django_filters.FilterSet):
    """RF10: filtros da consulta de atividades de um projeto.

    GET /api/projetos/<id>/atividades/?status=&prioridade=&responsavel=
        &prazo_de=&prazo_ate=&atrasada=
    """

    status = django_filters.ChoiceFilter(
        choices=StatusAtividade.choices
    )

    prioridade = django_filters.ChoiceFilter(
        choices=Prioridade.choices
    )

    # id do MembroEquipe responsável
    responsavel = django_filters.NumberFilter(
        field_name="responsaveis__id"
    )

    prazo_de = django_filters.DateFilter(
        field_name="prazo",
        lookup_expr="gte"
    )

    prazo_ate = django_filters.DateFilter(
        field_name="prazo",
        lookup_expr="lte"
    )

    atrasada = django_filters.BooleanFilter(
        method="filtrar_atrasada"
    )

    class Meta:
        model = Atividade
        fields = [
            "status",
            "prioridade",
            "responsavel",
            "prazo_de",
            "prazo_ate",
            "atrasada",
        ]

    def filtrar_atrasada(self, queryset, name, value):
        # RN08: prazo vencido e não concluída.
        condicao = (
            Q(prazo__lt=timezone.localdate())
            & ~Q(status=StatusAtividade.CONCLUIDA)
        )

        if value:
            return queryset.filter(condicao)

        return queryset.exclude(condicao)
