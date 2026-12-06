from django.urls import path

from .views import (
    AtividadeDetalheView,
    AtividadeListaCriacaoView,
    AtividadeStatusView,
)

urlpatterns = [
    path(
        "",
        AtividadeListaCriacaoView.as_view(),
        name="atividades-lista"
    ),
    path(
        "<int:pk>/",
        AtividadeDetalheView.as_view(),
        name="atividades-detalhe"
    ),
    path(
        "<int:pk>/status/",
        AtividadeStatusView.as_view(),
        name="atividades-status"
    ),
]