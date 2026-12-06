from datetime import timedelta
from itertools import count

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.projetos.enums import PapelEquipe
from apps.projetos.models import MembroEquipe, Projeto
from apps.usuarios.models import Usuario

from .enums import Prioridade, StatusAtividade
from .models import Atividade

_cpfs = count(5000)


def criar_usuario(email):
    return Usuario.objects.create_user(
        email,
        "Senha#Forte2026",
        nome=email.split("@")[0],
        cpf=str(next(_cpfs)).zfill(11),
        link_lattes="https://lattes.cnpq.br/1"
    )


class BaseApi(APITestCase):

    def setUp(self):
        hoje = timezone.localdate()
        self.hoje = hoje

        self.projeto = Projeto.objects.create(
            titulo="Projeto",
            resumo="r",
            objetivos="o",
            data_inicio=hoje - timedelta(days=30),
            data_prevista_termino=hoje + timedelta(days=60),
        )
        self.outro_projeto = Projeto.objects.create(
            titulo="Outro",
            resumo="r",
            objetivos="o",
            data_inicio=hoje - timedelta(days=30),
            data_prevista_termino=hoje + timedelta(days=60),
        )

        self.u_coord = criar_usuario("coord@x.com")
        self.u_m1 = criar_usuario("m1@x.com")
        self.u_m2 = criar_usuario("m2@x.com")
        self.u_fora = criar_usuario("fora@x.com")
        self.u_inativo = criar_usuario("inativo@x.com")
        self.u_outro_coord = criar_usuario("outrocoord@x.com")

        def membro(usuario, projeto, papel, ativo=True):
            return MembroEquipe.objects.create(
                usuario=usuario,
                projeto=projeto,
                papel=papel,
                ativo=ativo
            )

        self.coord = membro(
            self.u_coord, self.projeto, PapelEquipe.COORDENADOR
        )
        self.m1 = membro(self.u_m1, self.projeto, PapelEquipe.MEMBRO)
        self.m2 = membro(self.u_m2, self.projeto, PapelEquipe.MEMBRO)
        self.m_inativo = membro(
            self.u_inativo, self.projeto, PapelEquipe.MEMBRO, ativo=False
        )
        self.m_outro = membro(
            self.u_outro_coord, self.outro_projeto, PapelEquipe.COORDENADOR
        )

        self.lista = reverse(
            "atividades-lista", args=[self.projeto.pk]
        )

    # --- utilitários ---

    def dados(self, **extra):
        base = {
            "titulo": "Revisar literatura",
            "descricao": "Levantar artigos recentes.",
            "prazo": str(self.hoje + timedelta(days=10)),
            "prioridade": Prioridade.ALTA,
            "criterio_aceitacao": "Mínimo de 20 artigos.",
            "responsaveis_ids": [self.m1.pk],
        }
        base.update(extra)
        return base

    def criar(self, **extra):
        self.client.force_authenticate(self.u_coord)
        resposta = self.client.post(
            self.lista, self.dados(**extra), format="json"
        )
        self.assertEqual(resposta.status_code, 201, resposta.content)
        return resposta.json()

    def detalhe(self, pk, projeto=None):
        return reverse(
            "atividades-detalhe",
            args=[(projeto or self.projeto).pk, pk]
        )

    def status_url(self, pk, projeto=None):
        return reverse(
            "atividades-status",
            args=[(projeto or self.projeto).pk, pk]
        )


class CadastroTests(BaseApi):

    def test_coordenador_cadastra_atividade(self):
        self.client.force_authenticate(self.u_coord)

        resposta = self.client.post(
            self.lista, self.dados(), format="json"
        )

        self.assertEqual(resposta.status_code, 201)
        corpo = resposta.json()
        self.assertEqual(corpo["titulo"], "Revisar literatura")
        self.assertEqual(corpo["status"], StatusAtividade.PENDENTE)
        self.assertFalse(corpo["atrasada"])
        self.assertEqual(
            [r["id"] for r in corpo["responsaveis"]], [self.m1.pk]
        )
        self.assertEqual(corpo["responsaveis"][0]["email"], "m1@x.com")
        self.assertTrue(
            Atividade.objects.filter(projeto=self.projeto).exists()
        )

    def test_coordenador_atribui_varios_responsaveis(self):
        corpo = self.criar(
            responsaveis_ids=[self.m1.pk, self.m2.pk, self.m1.pk]
        )

        self.assertEqual(
            sorted(r["id"] for r in corpo["responsaveis"]),
            sorted([self.m1.pk, self.m2.pk])
        )

    def test_coordenador_pode_ser_responsavel(self):
        corpo = self.criar(responsaveis_ids=[self.coord.pk])

        self.assertEqual(corpo["responsaveis"][0]["papel"], "COORDENADOR")

    def test_membro_nao_cadastra_atividade(self):
        self.client.force_authenticate(self.u_m1)

        resposta = self.client.post(
            self.lista, self.dados(), format="json"
        )

        self.assertEqual(resposta.status_code, 403)
        self.assertFalse(Atividade.objects.exists())

    def test_quem_nao_participa_do_projeto_nao_cadastra_nem_lista(self):
        self.client.force_authenticate(self.u_fora)

        self.assertEqual(
            self.client.post(
                self.lista, self.dados(), format="json"
            ).status_code,
            403
        )
        self.assertEqual(self.client.get(self.lista).status_code, 403)

    def test_coordenador_de_outro_projeto_nao_cadastra(self):
        self.client.force_authenticate(self.u_outro_coord)

        resposta = self.client.post(
            self.lista, self.dados(), format="json"
        )

        self.assertEqual(resposta.status_code, 403)

    def test_membro_inativo_nao_acessa(self):
        self.client.force_authenticate(self.u_inativo)

        self.assertEqual(self.client.get(self.lista).status_code, 403)

    def test_sem_login_nao_acessa(self):
        self.assertEqual(self.client.get(self.lista).status_code, 403)
        self.assertEqual(
            self.client.post(
                self.lista, self.dados(), format="json"
            ).status_code,
            403
        )

    def test_exige_ao_menos_um_responsavel(self):
        self.client.force_authenticate(self.u_coord)

        sem_campo = self.dados()
        del sem_campo["responsaveis_ids"]

        for corpo in (sem_campo, self.dados(responsaveis_ids=[])):
            resposta = self.client.post(self.lista, corpo, format="json")

            self.assertEqual(resposta.status_code, 400)
            self.assertIn("responsaveis_ids", resposta.json())

        self.assertFalse(Atividade.objects.exists())

    def test_responsavel_de_outro_projeto_e_recusado(self):
        self.client.force_authenticate(self.u_coord)

        resposta = self.client.post(
            self.lista,
            self.dados(responsaveis_ids=[self.m_outro.pk]),
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(Atividade.objects.exists())

    def test_responsavel_inativo_e_recusado(self):
        self.client.force_authenticate(self.u_coord)

        resposta = self.client.post(
            self.lista,
            self.dados(responsaveis_ids=[self.m_inativo.pk]),
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(Atividade.objects.exists())

    def test_responsavel_inexistente_e_recusado(self):
        self.client.force_authenticate(self.u_coord)

        resposta = self.client.post(
            self.lista,
            self.dados(responsaveis_ids=[999999]),
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)

    def test_prazo_fora_do_periodo_do_projeto_e_recusado(self):
        self.client.force_authenticate(self.u_coord)

        resposta = self.client.post(
            self.lista,
            self.dados(prazo=str(self.hoje + timedelta(days=500))),
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("prazo", resposta.json())

    def test_campos_obrigatorios(self):
        self.client.force_authenticate(self.u_coord)

        for campo in (
            "titulo", "descricao", "prazo",
            "prioridade", "criterio_aceitacao"
        ):
            corpo = self.dados()
            del corpo[campo]

            resposta = self.client.post(self.lista, corpo, format="json")

            self.assertEqual(resposta.status_code, 400, campo)
            self.assertIn(campo, resposta.json())

    def test_prioridade_invalida(self):
        self.client.force_authenticate(self.u_coord)

        resposta = self.client.post(
            self.lista, self.dados(prioridade="URGENTE"), format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("prioridade", resposta.json())

    def test_status_enviado_no_cadastro_e_ignorado(self):
        corpo = self.criar(status=StatusAtividade.CONCLUIDA)

        self.assertEqual(corpo["status"], StatusAtividade.PENDENTE)


class LeituraTests(BaseApi):

    def test_membro_lista_so_atividades_do_proprio_projeto(self):
        self.criar()
        Atividade.objects.create(
            projeto=self.outro_projeto,
            titulo="De outro projeto",
            descricao="d",
            prazo=self.hoje + timedelta(days=5),
            prioridade=Prioridade.BAIXA,
            criterio_aceitacao="c"
        )

        self.client.force_authenticate(self.u_m2)
        resposta = self.client.get(self.lista)

        self.assertEqual(resposta.status_code, 200)
        titulos = [a["titulo"] for a in resposta.json()]
        self.assertEqual(titulos, ["Revisar literatura"])

    def test_lista_ordenada_por_prazo(self):
        self.criar(titulo="Depois", prazo=str(self.hoje + timedelta(days=20)))
        self.criar(titulo="Antes", prazo=str(self.hoje + timedelta(days=2)))

        self.client.force_authenticate(self.u_m1)
        titulos = [a["titulo"] for a in self.client.get(self.lista).json()]

        self.assertEqual(titulos, ["Antes", "Depois"])

    def test_filtros_por_status_e_prioridade(self):
        self.criar(titulo="Alta", prioridade=Prioridade.ALTA)
        self.criar(titulo="Baixa", prioridade=Prioridade.BAIXA)

        self.client.force_authenticate(self.u_coord)

        por_prioridade = self.client.get(
            self.lista, {"prioridade": "BAIXA"}
        ).json()
        self.assertEqual([a["titulo"] for a in por_prioridade], ["Baixa"])

        em_andamento = self.client.get(
            self.lista, {"status": "EM_ANDAMENTO"}
        ).json()
        self.assertEqual(em_andamento, [])

    def test_detalhe_da_atividade(self):
        criada = self.criar()

        self.client.force_authenticate(self.u_m1)
        resposta = self.client.get(self.detalhe(criada["id"]))

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["id"], criada["id"])

    def test_atividade_na_rota_de_outro_projeto_da_404(self):
        criada = self.criar()

        self.client.force_authenticate(self.u_outro_coord)
        resposta = self.client.get(
            self.detalhe(criada["id"], projeto=self.outro_projeto)
        )

        self.assertEqual(resposta.status_code, 404)

    def test_atrasada_e_calculada(self):
        criada = self.criar()
        Atividade.objects.filter(pk=criada["id"]).update(
            prazo=self.hoje - timedelta(days=1)
        )

        self.client.force_authenticate(self.u_m1)
        corpo = self.client.get(self.detalhe(criada["id"])).json()

        self.assertTrue(corpo["atrasada"])


class EdicaoTests(BaseApi):

    def test_coordenador_edita_campos(self):
        criada = self.criar()
        novo_prazo = str(self.hoje + timedelta(days=15))

        resposta = self.client.patch(
            self.detalhe(criada["id"]),
            {
                "titulo": "Novo título",
                "prazo": novo_prazo,
                "prioridade": Prioridade.BAIXA,
                "criterio_aceitacao": "Novo critério",
            },
            format="json"
        )

        self.assertEqual(resposta.status_code, 200, resposta.content)
        corpo = resposta.json()
        self.assertEqual(corpo["titulo"], "Novo título")
        self.assertEqual(corpo["prazo"], novo_prazo)
        self.assertEqual(corpo["prioridade"], Prioridade.BAIXA)
        self.assertEqual(corpo["criterio_aceitacao"], "Novo critério")

    def test_membro_nao_edita(self):
        criada = self.criar()

        self.client.force_authenticate(self.u_m1)
        resposta = self.client.patch(
            self.detalhe(criada["id"]), {"titulo": "X"}, format="json"
        )

        self.assertEqual(resposta.status_code, 403)
        self.assertEqual(
            Atividade.objects.get(pk=criada["id"]).titulo,
            "Revisar literatura"
        )

    def test_patch_vazio_de_membro_tambem_e_recusado(self):
        criada = self.criar()

        self.client.force_authenticate(self.u_m1)
        resposta = self.client.patch(
            self.detalhe(criada["id"]), {}, format="json"
        )

        self.assertEqual(resposta.status_code, 403)

    def test_edicao_com_prazo_fora_do_periodo_e_recusada(self):
        criada = self.criar()

        resposta = self.client.patch(
            self.detalhe(criada["id"]),
            {"prazo": str(self.hoje + timedelta(days=500))},
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("prazo", resposta.json())

    def test_troca_de_responsaveis(self):
        criada = self.criar(responsaveis_ids=[self.m1.pk])

        resposta = self.client.patch(
            self.detalhe(criada["id"]),
            {"responsaveis_ids": [self.m2.pk]},
            format="json"
        )

        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertEqual(
            [r["id"] for r in resposta.json()["responsaveis"]],
            [self.m2.pk]
        )

    def test_inclusao_de_responsavel_mantem_os_atuais(self):
        criada = self.criar(responsaveis_ids=[self.m1.pk])

        resposta = self.client.patch(
            self.detalhe(criada["id"]),
            {"responsaveis_ids": [self.m1.pk, self.m2.pk]},
            format="json"
        )

        self.assertEqual(
            sorted(r["id"] for r in resposta.json()["responsaveis"]),
            sorted([self.m1.pk, self.m2.pk])
        )

    def test_nao_deixa_a_atividade_sem_responsavel(self):
        criada = self.criar(responsaveis_ids=[self.m1.pk])

        resposta = self.client.patch(
            self.detalhe(criada["id"]),
            {"responsaveis_ids": []},
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(
            Atividade.objects.get(pk=criada["id"]).responsaveis.count(), 1
        )

    def test_falha_na_troca_de_responsaveis_desfaz_a_edicao(self):
        criada = self.criar(responsaveis_ids=[self.m1.pk])

        resposta = self.client.patch(
            self.detalhe(criada["id"]),
            {
                "titulo": "Não deve ficar",
                "responsaveis_ids": [self.m_outro.pk],
            },
            format="json"
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(
            Atividade.objects.get(pk=criada["id"]).titulo,
            "Revisar literatura"
        )

    def test_status_nao_pode_ser_alterado_pela_edicao(self):
        criada = self.criar()

        self.client.patch(
            self.detalhe(criada["id"]),
            {"status": StatusAtividade.CONCLUIDA},
            format="json"
        )

        self.assertEqual(
            Atividade.objects.get(pk=criada["id"]).status,
            StatusAtividade.PENDENTE
        )

    def test_put_nao_e_aceito(self):
        criada = self.criar()

        resposta = self.client.put(
            self.detalhe(criada["id"]), self.dados(), format="json"
        )

        self.assertEqual(resposta.status_code, 405)


class ExclusaoTests(BaseApi):

    def test_coordenador_exclui(self):
        criada = self.criar()

        resposta = self.client.delete(self.detalhe(criada["id"]))

        self.assertEqual(resposta.status_code, 204)
        self.assertFalse(Atividade.objects.filter(pk=criada["id"]).exists())

    def test_membro_nao_exclui(self):
        criada = self.criar()

        self.client.force_authenticate(self.u_m1)
        resposta = self.client.delete(self.detalhe(criada["id"]))

        self.assertEqual(resposta.status_code, 403)
        self.assertTrue(Atividade.objects.filter(pk=criada["id"]).exists())

    def test_nao_participante_nao_exclui(self):
        criada = self.criar()

        self.client.force_authenticate(self.u_fora)
        resposta = self.client.delete(self.detalhe(criada["id"]))

        self.assertEqual(resposta.status_code, 403)


class StatusTests(BaseApi):

    def setUp(self):
        super().setUp()
        self.criada = self.criar(
            responsaveis_ids=[self.m1.pk]
        )
        self.url = self.status_url(self.criada["id"])

    def alterar(self, usuario, novo):
        self.client.force_authenticate(usuario)
        return self.client.patch(
            self.url, {"status": novo}, format="json"
        )

    def test_responsavel_inicia_a_atividade(self):
        resposta = self.alterar(self.u_m1, StatusAtividade.EM_ANDAMENTO)

        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertEqual(
            resposta.json()["status"], StatusAtividade.EM_ANDAMENTO
        )
        self.assertEqual(
            Atividade.objects.get(pk=self.criada["id"]).status,
            StatusAtividade.EM_ANDAMENTO
        )

    def test_coordenador_responsavel_tambem_atualiza(self):
        corpo = self.criar(responsaveis_ids=[self.coord.pk])

        self.client.force_authenticate(self.u_coord)
        resposta = self.client.patch(
            self.status_url(corpo["id"]),
            {"status": StatusAtividade.EM_ANDAMENTO},
            format="json"
        )

        self.assertEqual(resposta.status_code, 200)

    def test_membro_que_nao_e_responsavel_nao_atualiza(self):
        resposta = self.alterar(self.u_m2, StatusAtividade.EM_ANDAMENTO)

        self.assertEqual(resposta.status_code, 403)
        self.assertEqual(
            Atividade.objects.get(pk=self.criada["id"]).status,
            StatusAtividade.PENDENTE
        )

    def test_coordenador_que_nao_e_responsavel_nao_atualiza(self):
        resposta = self.alterar(self.u_coord, StatusAtividade.EM_ANDAMENTO)

        self.assertEqual(resposta.status_code, 403)

    def test_quem_nao_participa_nao_atualiza(self):
        resposta = self.alterar(self.u_fora, StatusAtividade.EM_ANDAMENTO)

        self.assertEqual(resposta.status_code, 403)

    def test_responsavel_nao_conclui_nem_envia_para_revisao(self):
        for novo in (
            StatusAtividade.CONCLUIDA,
            StatusAtividade.EM_REVISAO,
            StatusAtividade.PENDENTE,
        ):
            resposta = self.alterar(self.u_m1, novo)

            self.assertEqual(resposta.status_code, 400, novo)

        self.assertEqual(
            Atividade.objects.get(pk=self.criada["id"]).status,
            StatusAtividade.PENDENTE
        )

    def test_transicao_repetida_e_recusada(self):
        self.alterar(self.u_m1, StatusAtividade.EM_ANDAMENTO)

        resposta = self.alterar(self.u_m1, StatusAtividade.EM_ANDAMENTO)

        self.assertEqual(resposta.status_code, 400)

    def test_status_invalido(self):
        resposta = self.alterar(self.u_m1, "INEXISTENTE")

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("status", resposta.json())

    def test_status_ausente(self):
        self.client.force_authenticate(self.u_m1)

        resposta = self.client.patch(self.url, {}, format="json")

        self.assertEqual(resposta.status_code, 400)

    def test_sem_login(self):
        self.client.force_authenticate(None)

        resposta = self.client.patch(
            self.url,
            {"status": StatusAtividade.EM_ANDAMENTO},
            format="json"
        )

        self.assertEqual(resposta.status_code, 403)

    def test_atividade_de_outro_projeto_na_rota_da_404(self):
        self.client.force_authenticate(self.u_outro_coord)

        resposta = self.client.patch(
            self.status_url(self.criada["id"], projeto=self.outro_projeto),
            {"status": StatusAtividade.EM_ANDAMENTO},
            format="json"
        )

        self.assertEqual(resposta.status_code, 404)