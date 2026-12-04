from django.db import models


class Decisao(models.TextChoices):

    APROVADA = "APROVADA", "Aprovada"

    AJUSTES_SOLICITADOS = (
        "AJUSTES_SOLICITADOS",
        "Ajustes solicitados"
    )


class TipoItem(models.TextChoices):

    ARQUIVO = "ARQUIVO", "Arquivo"

    LINK = "LINK", "Link"