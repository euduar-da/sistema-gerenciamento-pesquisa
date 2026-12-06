"""Testes da API de projetos e equipe (RF03, RF04 e RF05).

Rodar (na pasta backend, com o ambiente virtual ativo):
    python manage.py test apps.projetos
"""
from datetime import date
from itertools import count

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.atividades.enums import Prioridade
from apps.atividades.models import Atividade
from apps.atividades.services import AtividadeService

from .enums import PapelEquipe, StatusProjeto
from .models import MembroEquipe, Projeto
from .services import ProjetoService

Usuario = get_user_model()

_cpfs = count(50000000001)

DADOS_PROJETO = dict(
    titulo="Pesquisa A",
    resumo="Resumo",
    objetivos="Objetivos",
    data_inicio=date(2026, 1, 1),
    data_prevista_termino=date(2026, 12, 31),
)

PROJETO_JSON = {
    "titulo": "Pesquisa B",
    "resumo": "Resumo B",
    "objetivos": "Objetivos B",
    "data_inicio": "2026-02-01",
    "data_prevista_termino": "2026-11-30",
}

DADOS_ATIVIDADE = dict(
    titulo="Elaborar relatório parcial",
    descricao="Descrição",
    prazo=date(2026, 6, 1),
    prioridade=Prioridade.ALTA,
    criterio_aceitacao="Critério",
)


def criar_usuario(email, nome):
    return Usuario.objects.create_user(
        email,
        "Senha#Forte2026",
        nome=nome,
        cpf=str(next(_cpfs)),
        link_lattes="https://lattes.cnpq.br/1",
    )


class BaseAPI(TestCase):
    """Ana coordena o projeto, Bruno é membro e Carla não participa."""

    def setUp(self):
        self.ana = criar_usuario("ana@exemplo.com", "Ana")
        self.bruno = criar_usuario("bruno@exemplo.com", "Bruno")
        self.carla = criar_usuario("carla@exemplo.com", "Carla")

        self.projeto = ProjetoService.criar_projeto(
            self.ana, dict(DADOS_PROJETO)
        )
        self.membro_ana = MembroEquipe.objects.get(
            projeto=self.projeto, usuario=self.ana
        )
        self.membro_bruno = ProjetoService.adicionar_membro(
            self.projeto, self.ana, self.bruno
        )

    # Auxiliares

    def cliente(self, usuario=None):
        cliente = APIClient()

        if usuario is not None:
            cliente.force_authenticate(usuario)

        return cliente

    def url_projeto(self, projeto=None):
        projeto = projeto or self.projeto
        return reverse("projetos-detalhe", args=[projeto.pk])

    def url_encerrar(self):
        return reverse("projetos-encerrar", args=[self.projeto.pk])

    def url_membros(self):
        return reverse("projetos-membros", args=[self.projeto.pk])

    def url_membro(self, membro):
        return reverse("projetos-membro", args=[self.projeto.pk, membro.pk])

    def criar_atividade(self, responsaveis):
        return AtividadeService.criar_atividade(
            self.projeto, self.ana, dict(DADOS_ATIVIDADE), responsaveis
        )


# ----------------------------------------------------------------------
# RF03: criar projeto
# ----------------------------------------------------------------------

class CriarProjetoTests(BaseAPI):

    def test_exige_login(self):
        resposta = self.cliente().post(
            reverse("projetos-lista"), PROJETO_JSON, format="json"
        )

        self.assertIn(resposta.status_code, (401, 403))

    def test_criador_vira_coordenador(self):
        resposta = self.cliente(self.carla).post(
            reverse("projetos-lista"), PROJETO_JSON, format="json"
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["meu_papel"], "COORDENADOR")
        self.assertEqual(resposta.json()["status"], "ATIVO")

        membro = MembroEquipe.objects.get(
            projeto_id=resposta.json()["id"], usuario=self.carla
        )
        self.assertEqual(membro.papel, PapelEquipe.COORDENADOR)

    def test_termino_antes_do_inicio_e_recusado(self):
        antes = Projeto.objects.count()
        dados = dict(
            PROJETO_JSON,
            data_inicio="2026-05-01",
            data_prevista_termino="2026-04-01",
        )

        resposta = self.cliente(self.carla).post(
            reverse("projetos-lista"), dados, format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("término", resposta.json()["mensagem"])
        self.assertEqual(Projeto.objects.count(), antes)

    def test_campo_obrigatorio_vazio_e_recusado(self):
        dados = dict(PROJETO_JSON)
        del dados["titulo"]

        resposta = self.cliente(self.carla).post(
            reverse("projetos-lista"), dados, format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("Título", resposta.json()["mensagem"])

    def test_status_enviado_na_criacao_e_ignorado(self):
        dados = dict(PROJETO_JSON, status="ENCERRADO")

        resposta = self.cliente(self.carla).post(
            reverse("projetos-lista"), dados, format="json"
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["status"], "ATIVO")


# ----------------------------------------------------------------------
# RF04: consultar, editar, excluir e encerrar
# ----------------------------------------------------------------------

class ConsultarProjetoTests(BaseAPI):

    def test_lista_so_os_projetos_do_usuario(self):
        resposta = self.cliente(self.carla).get(reverse("projetos-lista"))

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), [])

    def test_lista_mostra_o_papel_de_cada_um(self):
        ana = self.cliente(self.ana).get(reverse("projetos-lista")).json()
        bruno = self.cliente(self.bruno).get(reverse("projetos-lista")).json()

        self.assertEqual(ana[0]["meu_papel"], "COORDENADOR")
        self.assertEqual(bruno[0]["meu_papel"], "MEMBRO")

    def test_participante_consulta(self):
        resposta = self.cliente(self.bruno).get(self.url_projeto())

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["titulo"], "Pesquisa A")
        self.assertEqual(resposta.json()["percentual_progresso"], 0)

    def test_quem_nao_participa_recebe_404(self):
        resposta = self.cliente(self.carla).get(self.url_projeto())

        self.assertEqual(resposta.status_code, 404)

    def test_exige_login(self):
        resposta = self.cliente().get(self.url_projeto())

        self.assertIn(resposta.status_code, (401, 403))

    def test_membro_inativado_deixa_de_ver_o_projeto(self):
        ProjetoService.remover_membro(
            self.projeto, self.ana, self.membro_bruno
        )

        resposta = self.cliente(self.bruno).get(self.url_projeto())

        self.assertEqual(resposta.status_code, 404)


class EditarProjetoTests(BaseAPI):

    def test_coordenador_edita(self):
        resposta = self.cliente(self.ana).patch(
            self.url_projeto(), {"titulo": "Novo título"}, format="json"
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["titulo"], "Novo título")

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.titulo, "Novo título")

    def test_membro_nao_edita(self):
        resposta = self.cliente(self.bruno).patch(
            self.url_projeto(), {"titulo": "Invasão"}, format="json"
        )

        self.assertEqual(resposta.status_code, 403)

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.titulo, "Pesquisa A")

    def test_quem_nao_participa_recebe_404(self):
        resposta = self.cliente(self.carla).patch(
            self.url_projeto(), {"titulo": "Invasão"}, format="json"
        )

        self.assertEqual(resposta.status_code, 404)

    def test_status_nao_muda_por_edicao(self):
        resposta = self.cliente(self.ana).patch(
            self.url_projeto(), {"status": "ENCERRADO"}, format="json"
        )

        self.assertEqual(resposta.status_code, 200)

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.status, StatusProjeto.ATIVO)

    def test_termino_antes_do_inicio_e_recusado(self):
        resposta = self.cliente(self.ana).patch(
            self.url_projeto(),
            {"data_prevista_termino": "2025-12-31"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("término", resposta.json()["mensagem"])

    def test_nao_deixa_atividade_fora_do_novo_periodo(self):
        self.criar_atividade([self.membro_bruno])

        resposta = self.cliente(self.ana).patch(
            self.url_projeto(),
            {"data_inicio": "2026-07-01"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("atividades", resposta.json()["mensagem"])

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.data_inicio, date(2026, 1, 1))

    def test_coordenador_sem_equipe_gerencia_sozinho(self):
        # RN03: o coordenador pode gerenciar o projeto sem membros.
        projeto = ProjetoService.criar_projeto(
            self.carla, dict(DADOS_PROJETO)
        )

        resposta = self.cliente(self.carla).patch(
            self.url_projeto(projeto), {"titulo": "Sozinha"}, format="json"
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(projeto.membros.count(), 1)


class EncerrarProjetoTests(BaseAPI):

    def test_coordenador_encerra(self):
        resposta = self.cliente(self.ana).post(self.url_encerrar())

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["status"], "ENCERRADO")

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.status, StatusProjeto.ENCERRADO)

    def test_membro_nao_encerra(self):
        resposta = self.cliente(self.bruno).post(self.url_encerrar())

        self.assertEqual(resposta.status_code, 403)

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.status, StatusProjeto.ATIVO)

    def test_quem_nao_participa_recebe_404(self):
        resposta = self.cliente(self.carla).post(self.url_encerrar())

        self.assertEqual(resposta.status_code, 404)

    def test_encerrar_duas_vezes_e_recusado(self):
        self.cliente(self.ana).post(self.url_encerrar())

        resposta = self.cliente(self.ana).post(self.url_encerrar())

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("encerrado", resposta.json()["mensagem"])


class ExcluirProjetoTests(BaseAPI):

    def test_coordenador_exclui_com_as_atividades(self):
        self.criar_atividade([self.membro_bruno])

        resposta = self.cliente(self.ana).delete(self.url_projeto())

        self.assertEqual(resposta.status_code, 204)
        self.assertFalse(Projeto.objects.filter(pk=self.projeto.pk).exists())
        self.assertEqual(Atividade.objects.count(), 0)

    def test_membro_nao_exclui(self):
        resposta = self.cliente(self.bruno).delete(self.url_projeto())

        self.assertEqual(resposta.status_code, 403)
        self.assertTrue(Projeto.objects.filter(pk=self.projeto.pk).exists())

    def test_quem_nao_participa_recebe_404(self):
        resposta = self.cliente(self.carla).delete(self.url_projeto())

        self.assertEqual(resposta.status_code, 404)
        self.assertTrue(Projeto.objects.filter(pk=self.projeto.pk).exists())


# ----------------------------------------------------------------------
# RF05: equipe
# ----------------------------------------------------------------------

class ListarEquipeTests(BaseAPI):

    def test_participante_ve_a_equipe_e_os_papeis(self):
        resposta = self.cliente(self.bruno).get(self.url_membros())

        self.assertEqual(resposta.status_code, 200)

        equipe = {
            item["usuario"]["email"]: item["papel"]
            for item in resposta.json()
        }
        self.assertEqual(
            equipe,
            {"ana@exemplo.com": "COORDENADOR", "bruno@exemplo.com": "MEMBRO"},
        )

    def test_quem_nao_participa_recebe_404(self):
        resposta = self.cliente(self.carla).get(self.url_membros())

        self.assertEqual(resposta.status_code, 404)

    def test_inativos_ficam_ocultos_por_padrao(self):
        ProjetoService.remover_membro(
            self.projeto, self.ana, self.membro_bruno
        )

        padrao = self.cliente(self.ana).get(self.url_membros()).json()
        todos = self.cliente(self.ana).get(
            self.url_membros(), {"inclui_inativos": "true"}
        ).json()

        self.assertEqual(len(padrao), 1)
        self.assertEqual(len(todos), 2)


class AdicionarMembroTests(BaseAPI):

    def test_adiciona_pelo_email_sem_diferenciar_maiusculas(self):
        resposta = self.cliente(self.ana).post(
            self.url_membros(), {"email": "CARLA@Exemplo.com"}, format="json"
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["papel"], "MEMBRO")

        self.assertTrue(
            MembroEquipe.objects.filter(
                projeto=self.projeto, usuario=self.carla, ativo=True
            ).exists()
        )

    def test_adiciona_como_coordenador(self):
        resposta = self.cliente(self.ana).post(
            self.url_membros(),
            {"email": "carla@exemplo.com", "papel": "COORDENADOR"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["papel"], "COORDENADOR")

    def test_email_inexistente_e_recusado(self):
        resposta = self.cliente(self.ana).post(
            self.url_membros(), {"email": "ninguem@exemplo.com"}, format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("e-mail", resposta.json()["mensagem"])

    def test_usuario_ja_na_equipe_e_recusado(self):
        resposta = self.cliente(self.ana).post(
            self.url_membros(), {"email": "bruno@exemplo.com"}, format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("já participa", resposta.json()["mensagem"])

    def test_papel_invalido_e_recusado(self):
        resposta = self.cliente(self.ana).post(
            self.url_membros(),
            {"email": "carla@exemplo.com", "papel": "CHEFE"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("Papel", resposta.json()["mensagem"])

    def test_membro_nao_adiciona(self):
        resposta = self.cliente(self.bruno).post(
            self.url_membros(), {"email": "carla@exemplo.com"}, format="json"
        )

        self.assertEqual(resposta.status_code, 403)

    def test_membro_nao_descobre_quais_emails_existem(self):
        resposta = self.cliente(self.bruno).post(
            self.url_membros(), {"email": "ninguem@exemplo.com"}, format="json"
        )

        self.assertEqual(resposta.status_code, 403)

    def test_readicionar_inativo_reativa_o_mesmo_registro(self):
        self.cliente(self.ana).delete(self.url_membro(self.membro_bruno))

        resposta = self.cliente(self.ana).post(
            self.url_membros(), {"email": "bruno@exemplo.com"}, format="json"
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["id"], self.membro_bruno.pk)
        self.assertTrue(resposta.json()["ativo"])
        self.assertEqual(
            MembroEquipe.objects.filter(
                projeto=self.projeto, usuario=self.bruno
            ).count(),
            1,
        )


class AlterarPapelTests(BaseAPI):

    def test_coordenador_promove_membro(self):
        resposta = self.cliente(self.ana).patch(
            self.url_membro(self.membro_bruno),
            {"papel": "COORDENADOR"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 200)

        self.membro_bruno.refresh_from_db()
        self.assertEqual(self.membro_bruno.papel, PapelEquipe.COORDENADOR)

    def test_membro_nao_altera_papel(self):
        resposta = self.cliente(self.bruno).patch(
            self.url_membro(self.membro_bruno),
            {"papel": "COORDENADOR"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 403)

        self.membro_bruno.refresh_from_db()
        self.assertEqual(self.membro_bruno.papel, PapelEquipe.MEMBRO)

    def test_nao_rebaixa_o_ultimo_coordenador(self):
        resposta = self.cliente(self.ana).patch(
            self.url_membro(self.membro_ana),
            {"papel": "MEMBRO"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("último", resposta.json()["mensagem"])

        self.membro_ana.refresh_from_db()
        self.assertEqual(self.membro_ana.papel, PapelEquipe.COORDENADOR)

    def test_rebaixa_quando_existe_outro_coordenador(self):
        ProjetoService.alterar_papel(
            self.projeto, self.ana, self.membro_bruno,
            PapelEquipe.COORDENADOR,
        )

        resposta = self.cliente(self.ana).patch(
            self.url_membro(self.membro_ana),
            {"papel": "MEMBRO"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 200)

        self.membro_ana.refresh_from_db()
        self.assertEqual(self.membro_ana.papel, PapelEquipe.MEMBRO)

    def test_papel_invalido_e_recusado(self):
        resposta = self.cliente(self.ana).patch(
            self.url_membro(self.membro_bruno),
            {"papel": "CHEFE"},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)


class RemoverMembroTests(BaseAPI):

    def test_coordenador_remove_por_inativacao(self):
        resposta = self.cliente(self.ana).delete(
            self.url_membro(self.membro_bruno)
        )

        self.assertEqual(resposta.status_code, 204)

        # O registro é preservado (RN11), só fica inativo.
        self.membro_bruno.refresh_from_db()
        self.assertFalse(self.membro_bruno.ativo)

    def test_nao_remove_o_ultimo_coordenador(self):
        resposta = self.cliente(self.ana).delete(
            self.url_membro(self.membro_ana)
        )

        self.assertEqual(resposta.status_code, 400)

        self.membro_ana.refresh_from_db()
        self.assertTrue(self.membro_ana.ativo)

    def test_nao_remove_unico_responsavel_de_atividade(self):
        self.criar_atividade([self.membro_bruno])

        resposta = self.cliente(self.ana).delete(
            self.url_membro(self.membro_bruno)
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("único responsável", resposta.json()["mensagem"])

        self.membro_bruno.refresh_from_db()
        self.assertTrue(self.membro_bruno.ativo)

    def test_membro_nao_remove(self):
        resposta = self.cliente(self.bruno).delete(
            self.url_membro(self.membro_ana)
        )

        self.assertEqual(resposta.status_code, 403)

        self.membro_ana.refresh_from_db()
        self.assertTrue(self.membro_ana.ativo)

    def test_participante_de_outro_projeto_recebe_404(self):
        outro = ProjetoService.criar_projeto(self.carla, dict(DADOS_PROJETO))
        membro_carla = MembroEquipe.objects.get(
            projeto=outro, usuario=self.carla
        )

        resposta = self.cliente(self.ana).delete(
            self.url_membro(membro_carla)
        )

        self.assertEqual(resposta.status_code, 404)

        membro_carla.refresh_from_db()
        self.assertTrue(membro_carla.ativo)