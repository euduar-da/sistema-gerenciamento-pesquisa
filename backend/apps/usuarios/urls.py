from django.urls import path

from .views import (
    CadastroView,
    EntrarView,
    PerfilView,
    SairView,
    SessaoView,
)

urlpatterns = [
    path("sessao/", SessaoView.as_view(), name="usuarios-sessao"),
    path("entrar/", EntrarView.as_view(), name="usuarios-entrar"),
    path("cadastro/", CadastroView.as_view(), name="usuarios-cadastro"),
    path("sair/", SairView.as_view(), name="usuarios-sair"),
    path("perfil/", PerfilView.as_view(), name="usuarios-perfil"),
]