from django.urls import path

from .views import ArquivoEntregaView, HomeView, PainelProjetoView


urlpatterns = [
    path("home/", HomeView.as_view(), name="dashboard-home"),
    path("projetos/<int:projeto_id>/", PainelProjetoView.as_view(), name="dashboard-projeto"),
    path("itens/<int:item_id>/arquivo/", ArquivoEntregaView.as_view(), name="dashboard-arquivo"),
]