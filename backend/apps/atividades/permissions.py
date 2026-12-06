from rest_framework.permissions import BasePermission

from apps.projetos.enums import PapelEquipe
from apps.projetos.models import MembroEquipe


def _membro_ativo(request, view):
    projeto_id = view.kwargs.get("projeto_id")

    if projeto_id is None or not request.user.is_authenticated:
        return None

    return MembroEquipe.objects.filter(
        projeto_id=projeto_id,
        usuario=request.user,
        ativo=True
    ).first()


class ParticipanteAtivoDoProjeto(BasePermission):
    message = (
        "Somente participantes ativos do projeto "
        "podem acessar as atividades."
    )

    def has_permission(self, request, view):
        return _membro_ativo(request, view) is not None


class CoordenadorDoProjeto(BasePermission):
    message = (
        "Somente coordenadores do projeto "
        "podem realizar esta operação."
    )

    def has_permission(self, request, view):
        membro = _membro_ativo(request, view)

        return (
            membro is not None
            and membro.papel == PapelEquipe.COORDENADOR
        )