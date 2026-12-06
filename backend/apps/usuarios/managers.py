from django.contrib.auth.models import BaseUserManager


class UsuarioManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email or not email.strip():
            raise ValueError("O e-mail é obrigatório.")

        email = self.normalize_email(email).strip().lower()

        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        usuario = self.model(
            email=email,
            **extra_fields
        )

        usuario.set_password(password)
        usuario.save(using=self._db)

        return usuario

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("O superusuário deve ser staff.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError(
                "O superusuário deve ter is_superuser=True."
            )

        return self.create_user(
            email,
            password,
            **extra_fields
        )