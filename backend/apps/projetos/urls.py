from django.urls import path

from .views import (
    MembroDetalheView,
    MembroListaView,
    ProjetoDetalheView,
    ProjetoEncerrarView,
    ProjetoListaView,
)

urlpatterns = [
    path("", ProjetoListaView.as_view(), name="projetos-lista"),
    path(
        "<int:projeto_id>/",
        ProjetoDetalheView.as_view(),
        name="projetos-detalhe"
    ),
    path(
        "<int:projeto_id>/encerrar/",
        ProjetoEncerrarView.as_view(),
        name="projetos-encerrar"
    ),
    path(
        "<int:projeto_id>/membros/",
        MembroListaView.as_view(),
        name="projetos-membros"
    ),
    path(
        "<int:projeto_id>/membros/<int:membro_id>/",
        MembroDetalheView.as_view(),
        name="projetos-membro"
    ),
]