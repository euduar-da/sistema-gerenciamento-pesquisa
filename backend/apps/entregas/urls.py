from django.urls import path

from .views import AvaliarEntregaView, EntregaListView


urlpatterns = [
    path("", EntregaListView.as_view(), name="entregas-listar"),
    path("<int:pk>/avaliar/", AvaliarEntregaView.as_view(), name="entregas-avaliar"),
]
