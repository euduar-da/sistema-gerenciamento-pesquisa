"""Testes dos filtros da consulta de atividades (RF10).

Rodar (na pasta backend, com o ambiente virtual ativo):
    python manage.py test apps.atividades
"""
from datetime import date
from itertools import count

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.projetos.enums import PapelEquipe
from apps.projetos.services import ProjetoService

from .enums import Prioridade, StatusAtividade
from .services import AtividadeService

Usuario = get_user_model()

_cpfs = count(90000000001)


def criar_usuario(email, nome):
    return Usuario.objects.create_user(
        email,
        "Senha#Forte2026",
        nome=nome,
        cpf=str(next(_cpfs)),
        link_lattes="https://lattes.cnpq.br/1",
    )


class FiltrosAtividadeTests(TestCase):

    def setUp(self):
        self.coord = criar_usuario("coord@teste.com", "Coordenadora")
        self.membro = criar_usuario("membro@teste.com", "Membro")
        self.outro = criar_usuario("outro@teste.com", "Membro 2")

        self.projeto = ProjetoService.criar_projeto(self.coord, dict(
            titulo="Projeto",
            resumo="Resumo",
            objetivos="Objetivos",
            data_inicio=date(2020, 1, 1),
            data_prevista_termino=date(2040, 12, 31),
        ))
        self.m_membro = ProjetoService.adicionar_membro(
            self.projeto, self.coord, self.membro, PapelEquipe.MEMBRO
        )
        self.m_outro = ProjetoService.adicionar_membro(
            self.projeto, self.coord, self.outro, PapelEquipe.MEMBRO
        )

        def atividade(titulo, prazo, responsavel):
            return AtividadeService.criar_atividade(
                self.projeto,
                self.coord,
                dict(
                    titulo=titulo,
                    descricao="D",
                    prazo=prazo,
                    prioridade=Prioridade.MEDIA,
                    criterio_aceitacao="C",
                ),
                [responsavel]
            )

        # "Antiga" tem prazo vencido: está atrasada (RN08).
        self.antiga = atividade("Antiga", date(2021, 1, 1), self.m_outro)
        self.futura = atividade("Futura", date(2039, 1, 1), self.m_membro)

        self.api = APIClient()
        self.api.force_authenticate(self.membro)
        self.url = reverse("atividades-lista", args=[self.projeto.pk])

    def titulos(self, **filtros):
        resposta = self.api.get(self.url, filtros)
        self.assertEqual(resposta.status_code, 200, resposta.content)
        return [a["titulo"] for a in resposta.json()]

    def test_sem_filtro(self):
        self.assertEqual(self.titulos(), ["Antiga", "Futura"])

    def test_por_responsavel(self):
        self.assertEqual(
            self.titulos(responsavel=self.m_outro.pk), ["Antiga"]
        )

    def test_por_prazo(self):
        self.assertEqual(self.titulos(prazo_de="2030-01-01"), ["Futura"])
        self.assertEqual(self.titulos(prazo_ate="2030-01-01"), ["Antiga"])

    def test_atrasadas(self):
        self.assertEqual(self.titulos(atrasada="true"), ["Antiga"])
        self.assertEqual(self.titulos(atrasada="false"), ["Futura"])

    def test_por_status(self):
        AtividadeService.atualizar_status(
            self.futura, self.membro, StatusAtividade.EM_ANDAMENTO
        )
        self.assertEqual(self.titulos(status="EM_ANDAMENTO"), ["Futura"])

    def test_indica_papel_do_usuario(self):
        dados = {a["titulo"]: a for a in self.api.get(self.url).json()}

        self.assertTrue(dados["Futura"]["sou_responsavel"])
        self.assertFalse(dados["Antiga"]["sou_responsavel"])
        self.assertFalse(dados["Futura"]["sou_coordenador"])
        self.assertEqual(dados["Futura"]["status_display"], "Pendente")
