from rest_framework.permissions import BasePermission


class PodeCadastrarProjeto(BasePermission):
    message = "Somente coordenadores autorizados podem cadastrar projetos."

    def has_permission(self, request, view):
        return request.user.has_perm("projetos.add_projeto")