from django.db import models


class StatusAtividade(models.TextChoices):

    PENDENTE = "PENDENTE", "Pendente"

    EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"

    EM_REVISAO = "EM_REVISAO", "Em revisão"

    CONCLUIDA = "CONCLUIDA", "Concluída"


class Prioridade(models.TextChoices):

    BAIXA = "BAIXA", "Baixa"

    MEDIA = "MEDIA", "Média"

    ALTA = "ALTA", "Alta"