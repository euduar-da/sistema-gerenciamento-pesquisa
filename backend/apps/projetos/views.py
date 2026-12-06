from rest_framework.generics import CreateAPIView
from rest_framework.permissions import IsAuthenticated

from .permissions import PodeCadastrarProjeto
from .serializers import ProjetoCriacaoSerializer


class ProjetoCriacaoView(CreateAPIView):
    serializer_class = ProjetoCriacaoSerializer
    permission_classes = [IsAuthenticated, PodeCadastrarProjeto]

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)