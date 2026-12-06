from rest_framework.permissions import BasePermission


def pode_cadastrar_projeto(usuario):
    if not usuario.is_authenticated or not usuario.is_active:
        return False

    return usuario.groups.filter(
        name="Coordenadores",
        permissions__codename="add_projeto",
        permissions__content_type__app_label="projetos",
        permissions__content_type__model="projeto",
    ).exists()


class PodeCadastrarProjeto(BasePermission):
    message = "Somente coordenadores autorizados podem cadastrar projetos."

    def has_permission(self, request, view):
        return pode_cadastrar_projeto(request.user)