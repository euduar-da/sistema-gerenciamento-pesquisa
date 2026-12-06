from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):

    ordering = ("email",)
    list_display = ("email", "nome", "cpf", "is_active", "is_staff")
    search_fields = ("email", "nome", "cpf")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Dados pessoais", {"fields": (
            "nome", "cpf", "titulacao", "instituicao_origem", "link_lattes"
        )}),
        ("Permissões", {"fields": (
            "is_active", "is_staff", "is_superuser",
            "groups", "user_permissions"
        )}),
        ("Datas importantes", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "email", "nome", "cpf", "link_lattes",
                "titulacao", "instituicao_origem",
                "password1", "password2",
            ),
        }),
    )