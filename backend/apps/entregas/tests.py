"""Testes da API de entregas (RF08 e RF09).

Rodar (na pasta backend, com o ambiente virtual ativo):
    python manage.py test apps.entregas
"""
import shutil
import tempfile
from datetime import date
from itertools import count

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.atividades.enums import Prioridade, StatusAtividade
from apps.atividades.models import Atividade
from apps.atividades.services import AtividadeService
from apps.projetos.enums import PapelEquipe
from apps.projetos.services import ProjetoService

from .models import Entrega

Usuario = get_user_model()

_cpfs = count(80000000001)

MEDIA_TESTE = tempfile.mkdtemp()


def criar_usuario(email, nome):
    return Usuario.objects.create_user(
        email,
        "Senha#Forte2026",
        nome=nome,
        cpf=str(next(_cpfs)),
        link_lattes="https://lattes.cnpq.br/1",
    )


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class EntregaApiTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)

    def setUp(self):
        self.coord = criar_usuario("coord@teste.com", "Coordenadora")
        self.membro = criar_usuario("membro@teste.com", "Membro")
        self.outro = criar_usuario("outro@teste.com", "Membro 2")

        self.projeto = ProjetoService.criar_projeto(self.coord, dict(
            titulo="Projeto",
            resumo="Resumo",
            objetivos="Objetivos",
            data_inicio=date(2026, 1, 1),
            data_prevista_termino=date(2027, 12, 31),
        ))
        self.m_membro = ProjetoService.adicionar_membro(
            self.projeto, self.coord, self.membro, PapelEquipe.MEMBRO
        )
        ProjetoService.adicionar_membro(
            self.projeto, self.coord, self.outro, PapelEquipe.MEMBRO
        )

        self.atividade = AtividadeService.criar_atividade(
            self.projeto,
            self.coord,
            dict(
                titulo="Revisão bibliográfica",
                descricao="Levantar artigos",
                prazo=date(2027, 3, 1),
                prioridade=Prioridade.ALTA,
                criterio_aceitacao="20 artigos",
            ),
            [self.m_membro]
        )
        AtividadeService.atualizar_status(
            self.atividade, self.membro, StatusAtividade.EM_ANDAMENTO
        )

        self.api = APIClient()

    def entrar(self, usuario):
        self.api.force_authenticate(usuario)

    def status_atual(self):
        return Atividade.objects.get(pk=self.atividade.pk).status

    def submeter(self, usuario=None, **dados):
        self.entrar(usuario or self.membro)
        corpo = {"atividade": self.atividade.pk}
        corpo.update(dados)
        return self.api.post("/api/entregas/", corpo, format="multipart")

    # ---------------------------------------------------------- RF08

    def test_submeter_entrega_com_arquivo_e_link(self):
        resposta = self.submeter(
            descricao="Segue a revisão",
            arquivos=[
                SimpleUploadedFile("revisao.pdf", b"%PDF-1.4 teste"),
                SimpleUploadedFile("tabela.csv", b"a;b"),
            ],
            links=["https://drive.google.com/x"],
        )

        self.assertEqual(resposta.status_code, 201, resposta.data)
        self.assertEqual(len(resposta.data["itens"]), 3)
        self.assertEqual(self.status_atual(), StatusAtividade.EM_REVISAO)

        # O arquivo enviado pode ser baixado pela rota protegida.
        item = next(
            i for i in resposta.data["itens"] if i["tipo"] == "ARQUIVO"
        )
        download = self.api.get(item["url"])
        self.assertEqual(download.status_code, 200)
        self.assertEqual(
            b"".join(download.streaming_content), b"%PDF-1.4 teste"
        )

    def test_cenario1_rn06_entrega_sem_item(self):
        resposta = self.submeter(descricao="Sem anexos")

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("pelo menos", resposta.data["mensagem"])
        self.assertEqual(Entrega.objects.count(), 0)
        self.assertEqual(self.status_atual(), StatusAtividade.EM_ANDAMENTO)

    def test_entrega_sem_descricao(self):
        resposta = self.submeter(links=["https://exemplo.com"])

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(Entrega.objects.count(), 0)

    def test_link_invalido(self):
        resposta = self.submeter(descricao="X", links=["não é link"])

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("Links", resposta.data["mensagem"])

    def test_rn05_nao_responsavel_nao_submete(self):
        resposta = self.submeter(
            self.outro, descricao="X", links=["https://exemplo.com"]
        )

        self.assertEqual(resposta.status_code, 403)
        self.assertEqual(Entrega.objects.count(), 0)

    def test_quem_nao_participa_recebe_404(self):
        estranho = criar_usuario("fora@teste.com", "De Fora")
        resposta = self.submeter(
            estranho, descricao="X", links=["https://exemplo.com"]
        )

        self.assertEqual(resposta.status_code, 404)

    def test_historico_de_entregas(self):
        self.submeter(descricao="Primeira", links=["https://a.com"])

        self.entrar(self.outro)
        resposta = self.api.get(
            "/api/entregas/", {"atividade": self.atividade.pk}
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]["descricao"], "Primeira")

    # ---------------------------------------------------- RF09 / RN07

    def entrega_id(self):
        resposta = self.submeter(
            descricao="Entrega", links=["https://exemplo.com"]
        )
        return resposta.data["id"]

    def avaliar(self, usuario, entrega, **corpo):
        self.entrar(usuario)
        return self.api.post(
            f"/api/entregas/{entrega}/avaliar/", corpo, format="json"
        )

    def test_cenario3_rn07_membro_nao_conclui(self):
        entrega = self.entrega_id()

        resposta = self.avaliar(self.membro, entrega, decisao="APROVADA")

        self.assertEqual(resposta.status_code, 403)
        self.assertEqual(self.status_atual(), StatusAtividade.EM_REVISAO)

    def test_ajustes_exigem_parecer_e_voltam_para_andamento(self):
        entrega = self.entrega_id()

        resposta = self.avaliar(
            self.coord, entrega,
            decisao="AJUSTES_SOLICITADOS", parecer=""
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.status_atual(), StatusAtividade.EM_REVISAO)

        resposta = self.avaliar(
            self.coord, entrega,
            decisao="AJUSTES_SOLICITADOS", parecer="Faltou a tabela"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(self.status_atual(), StatusAtividade.EM_ANDAMENTO)

    def test_coordenador_aprova_e_conclui(self):
        entrega = self.entrega_id()

        resposta = self.avaliar(self.coord, entrega, decisao="APROVADA")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["avaliacao"]["decisao"], "APROVADA")
        self.assertEqual(self.status_atual(), StatusAtividade.CONCLUIDA)

        # Só avalia uma vez.
        resposta = self.avaliar(self.coord, entrega, decisao="APROVADA")
        self.assertEqual(resposta.status_code, 400)
