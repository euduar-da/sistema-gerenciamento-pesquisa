from django.db import models


class PapelEquipe(models.TextChoices):

    COORDENADOR = "COORDENADOR", "Coordenador"
    MEMBRO = "MEMBRO", "Membro"


class StatusProjeto(models.TextChoices):

    ATIVO = "ATIVO", "Ativo"
    ENCERRADO = "ENCERRADO", "Encerrado"