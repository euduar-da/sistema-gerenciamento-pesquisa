from django.urls import path

from .views import ProjetoCriacaoView


urlpatterns = [
    path("", ProjetoCriacaoView.as_view(), name="projetos-criar"),
]