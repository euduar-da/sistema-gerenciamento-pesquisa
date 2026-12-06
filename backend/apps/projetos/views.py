from rest_framework.generics import CreateAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import ProjetoCriacaoSerializer


class ProjetoCriacaoView(CreateAPIView):
    serializer_class = ProjetoCriacaoSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)