"""Testes das regras de negócio (RF/RN) sobre os models e os serviços.
Rodar (na pasta backend, com o ambiente virtual ativo):  python manage.py test apps
"""
from datetime import date, timedelta
from itertools import count
from django.test import TestCase
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.core.exceptions import ValidationError, PermissionDenied
from apps.usuarios.models import Usuario
from apps.projetos.models import Projeto, MembroEquipe
from apps.projetos.enums import PapelEquipe
from apps.atividades.models import Atividade
from apps.atividades.enums import StatusAtividade, Prioridade
from apps.atividades.services import AtividadeService
from apps.entregas.services import EntregaService
from apps.entregas.models import Entrega, ItemEntrega, Avaliacao
from apps.entregas.enums import Decisao, TipoItem

_cpfs = count(1)
def U(email, nome="X"):
    cpf = str(next(_cpfs)).zfill(11)
    return Usuario.objects.create_user(email, "senha123", nome=nome, cpf=cpf, link_lattes="https://lattes.cnpq.br/1")
def P(titulo="P"):
    return Projeto.objects.create(titulo=titulo, resumo="r", objetivos="o", data_inicio=date(2026,1,1), data_prevista_termino=date(2026,12,31))
def M(u, p, papel): return MembroEquipe.objects.create(usuario=u, projeto=p, papel=papel)
DADOS = dict(titulo="A", descricao="d", prazo=date(2026,6,1), prioridade=Prioridade.ALTA, criterio_aceitacao="c")
LINK = lambda url="https://x.com": ItemEntrega(tipo=TipoItem.LINK, nome="l", endereco=url)

class Base(TestCase):
    def setUp(self):
        self.p = P(); self.p2 = P("P2")
        self.uc, self.u1, self.u2, self.uo = U("c@x.com"), U("m1@x.com"), U("m2@x.com"), U("o@x.com")
        self.coord = M(self.uc, self.p, PapelEquipe.COORDENADOR)
        self.m1 = M(self.u1, self.p, PapelEquipe.MEMBRO)
        self.m2 = M(self.u2, self.p, PapelEquipe.MEMBRO)
        self.coord2 = M(self.uo, self.p2, PapelEquipe.COORDENADOR)
    def ativ(self, resp=None):
        return AtividadeService.criar_atividade(self.p, self.uc, dict(DADOS), resp or [self.m1])
    def entrega(self):
        a = self.ativ(); AtividadeService.atualizar_status(a, self.u1, StatusAtividade.EM_ANDAMENTO)
        e = AtividadeService.submeter_entrega(a, self.u1, "fiz", [LINK()])
        a.refresh_from_db(); return a, e

class Usuarios(Base):
    def test_RN10_email_unico_sem_diferenciar_maiusculas(self):
        with self.assertRaises(IntegrityError), transaction.atomic(): U("C@X.com")
    def test_RF01_lattes_obrigatorio(self):
        u = Usuario(email="n@x.com", nome="n", cpf="12345678901", link_lattes=""); u.set_password("x")
        with self.assertRaises(ValidationError): u.full_clean()
    def test_RN10_cpf_obrigatorio_e_unico(self):
        u = Usuario(email="n@x.com", nome="n", link_lattes="https://l.br/1"); u.set_password("x")
        with self.assertRaises(ValidationError): u.full_clean()
        u.cpf = Usuario.objects.get(email="c@x.com").cpf
        with self.assertRaises(ValidationError): u.full_clean()
    def test_RN10_cpf_obrigatorio(self):
        u = Usuario(email="n@x.com", nome="n", link_lattes="https://l.br/1"); u.set_password("x")
        with self.assertRaises(ValidationError): u.full_clean()
    def test_RF01_titulacao_e_instituicao_opcionais(self):
        u = Usuario(email="n@x.com", nome="n", cpf="12345678901", link_lattes="https://l.br/1"); u.set_password("x"); u.full_clean()

class Projetos(Base):
    def test_periodo_invalido(self):
        p = Projeto(titulo="t", resumo="r", objetivos="o", data_inicio=date(2026,5,1), data_prevista_termino=date(2026,4,1))
        with self.assertRaises(ValidationError): p.full_clean()
    def test_RN04_membro_unico_por_projeto(self):
        with self.assertRaises(IntegrityError), transaction.atomic(): M(self.u1, self.p, PapelEquipe.MEMBRO)
    def test_RN03_nao_rebaixar_ultimo_coordenador(self):
        with self.assertRaises(ValidationError): self.coord.alterar_papel(PapelEquipe.MEMBRO)
    def test_RN03_pode_rebaixar_se_houver_outro(self):
        M(U("c3@x.com"), self.p, PapelEquipe.COORDENADOR); self.coord.alterar_papel(PapelEquipe.MEMBRO)
    def test_RN03_nao_desativar_ultimo_coordenador(self):
        self.coord.ativo = False
        with self.assertRaises(ValidationError): self.coord.save()
        self.assertEqual(self.p.contar_coordenadores(), 1)
    def test_RN03_nao_excluir_ultimo_coordenador(self):
        with self.assertRaises((ValidationError, ProtectedError)): self.coord.delete()
    def test_RN09_progresso(self):
        self.assertEqual(self.p.calcular_progresso(), 0.0)
        a1, a2 = self.ativ(), self.ativ()
        a1.status = StatusAtividade.CONCLUIDA; a1.save()
        self.assertEqual(self.p.percentual_progresso, 50.0)
    def test_excluir_projeto_com_entregas(self):
        self.entrega(); self.p.delete()
    def test_RN08_atrasada(self):
        a = self.ativ(); a.prazo = date.today() - timedelta(days=1); a.save()
        self.assertTrue(a.atrasada); a.status = StatusAtividade.CONCLUIDA; self.assertFalse(a.atrasada)

class Atividades(Base):
    def test_RN01_so_coordenador_cria(self):
        with self.assertRaises(PermissionDenied): AtividadeService.criar_atividade(self.p, self.u1, dict(DADOS), [self.m1])
    def test_RN01_coordenador_de_outro_projeto_nao_cria(self):
        with self.assertRaises(PermissionDenied): AtividadeService.criar_atividade(self.p, self.uo, dict(DADOS), [self.m1])
    def test_RN01_so_coordenador_edita_e_exclui(self):
        a = self.ativ()
        with self.assertRaises(PermissionDenied): AtividadeService.editar_atividade(a, self.u1, {"titulo": "z"})
        with self.assertRaises(PermissionDenied): AtividadeService.excluir_atividade(a, self.u1)
        AtividadeService.editar_atividade(a, self.uc, {"titulo": "z"}); AtividadeService.excluir_atividade(a, self.uc)
    def test_RN04_responsavel_de_outro_projeto(self):
        with self.assertRaises(ValidationError): AtividadeService.criar_atividade(self.p, self.uc, dict(DADOS), [self.coord2])
        self.assertEqual(Atividade.objects.count(), 0)
    def test_RF06_exige_ao_menos_um_responsavel(self):
        with self.assertRaises(ValidationError): AtividadeService.criar_atividade(self.p, self.uc, dict(DADOS), [])
        self.assertEqual(Atividade.objects.count(), 0)
    def test_RF06_varios_responsaveis(self):
        a = self.ativ([self.m1, self.m2]); self.assertEqual(a.responsaveis.count(), 2)
    def test_RF06_status_inicial_pendente(self): self.assertEqual(self.ativ().status, StatusAtividade.PENDENTE)
    def test_RF06_nao_aceita_status_na_criacao(self):
        d = dict(DADOS, status=StatusAtividade.CONCLUIDA)
        with self.assertRaises(ValidationError): AtividadeService.criar_atividade(self.p, self.uc, d, [self.m1])
    def test_RF06_nao_remove_ultimo_responsavel(self):
        a = self.ativ()
        with self.assertRaises(ValidationError): AtividadeService.remover_responsavel(a, self.uc, self.m1)
    def test_RF06_prazo_dentro_do_cronograma_do_projeto(self):
        d = dict(DADOS, prazo=date(2030,1,1))
        with self.assertRaises(ValidationError): AtividadeService.criar_atividade(self.p, self.uc, d, [self.m1])
    def test_RN05_RN07_status(self):
        a = self.ativ()
        with self.assertRaises(PermissionDenied): AtividadeService.atualizar_status(a, self.u2, StatusAtividade.EM_ANDAMENTO)
        with self.assertRaises(ValidationError): AtividadeService.atualizar_status(a, self.u1, StatusAtividade.CONCLUIDA)
        AtividadeService.atualizar_status(a, self.u1, StatusAtividade.EM_ANDAMENTO)
        a.refresh_from_db(); self.assertEqual(a.status, StatusAtividade.EM_ANDAMENTO)
    def test_RN05_nao_participante(self):
        a = self.ativ()
        with self.assertRaises(PermissionDenied): AtividadeService.atualizar_status(a, self.uo, StatusAtividade.EM_ANDAMENTO)

class Entregas(Base):
    def _em_andamento(self):
        a = self.ativ(); AtividadeService.atualizar_status(a, self.u1, StatusAtividade.EM_ANDAMENTO); return a
    def test_RN06_exige_descricao(self):
        a = self._em_andamento()
        with self.assertRaises(ValidationError): AtividadeService.submeter_entrega(a, self.u1, "  ", [LINK()])
    def test_RN06_exige_item(self):
        a = self._em_andamento()
        with self.assertRaises(ValidationError): AtividadeService.submeter_entrega(a, self.u1, "ok", [])
        self.assertEqual(Entrega.objects.count(), 0)
    def test_RF08_so_em_andamento(self):
        a = self.ativ()
        with self.assertRaises(ValidationError): AtividadeService.submeter_entrega(a, self.u1, "ok", [LINK()])
    def test_RN05_so_responsavel_submete(self):
        a = self._em_andamento()
        with self.assertRaises(PermissionDenied): AtividadeService.submeter_entrega(a, self.u2, "ok", [LINK()])
    def test_RN07_submeter_leva_a_em_revisao(self):
        a, e = self.entrega()
        self.assertEqual(a.status, StatusAtividade.EM_REVISAO); self.assertEqual(e.itens.count(), 1); self.assertIsNotNone(e.data_hora_envio)
    def test_item_link_exige_endereco(self):
        with self.assertRaises(ValidationError): ItemEntrega(tipo=TipoItem.LINK, nome="l", endereco="").full_clean(exclude=["entrega"])
    def test_item_arquivo_exige_arquivo(self):
        with self.assertRaises(ValidationError): ItemEntrega(tipo=TipoItem.ARQUIVO, nome="l").full_clean(exclude=["entrega"])
    def test_RF08_reenvio_apos_ajustes(self):
        a, e = self.entrega(); a.solicitar_ajustes(self.coord); a.save()
        a.refresh_from_db(); self.assertEqual(a.status, StatusAtividade.EM_ANDAMENTO)
        AtividadeService.submeter_entrega(a, self.u1, "v2", [LINK("https://y.com")])
        self.assertEqual(a.entregas.count(), 2)

class Avaliacoes(Base):
    def test_RF09_ajustes_exigem_parecer(self):
        a, e = self.entrega()
        with self.assertRaises(ValidationError): Avaliacao(entrega=e, avaliador=self.coord, decisao=Decisao.AJUSTES_SOLICITADOS, parecer=" ").full_clean()
    def test_RF09_aprovar_sem_parecer_ok(self):
        a, e = self.entrega(); Avaliacao(entrega=e, avaliador=self.coord, decisao=Decisao.APROVADA).full_clean()
    def test_RN01_membro_nao_avalia(self):
        a, e = self.entrega()
        with self.assertRaises(ValidationError): Avaliacao(entrega=e, avaliador=self.m2, decisao=Decisao.APROVADA).full_clean()
    def test_RN01_coordenador_de_outro_projeto_nao_avalia(self):
        a, e = self.entrega()
        with self.assertRaises(ValidationError): Avaliacao(entrega=e, avaliador=self.coord2, decisao=Decisao.APROVADA).full_clean()
    def test_uma_avaliacao_por_entrega(self):
        a, e = self.entrega(); Avaliacao.objects.create(entrega=e, avaliador=self.coord, decisao=Decisao.APROVADA)
        with self.assertRaises(IntegrityError), transaction.atomic(): Avaliacao.objects.create(entrega=e, avaliador=self.coord, decisao=Decisao.APROVADA)
    def test_RN07_so_coordenador_conclui_em_revisao(self):
        a = self.ativ()
        with self.assertRaises(ValidationError): a.concluir(self.coord)
        a, e = self.entrega()
        with self.assertRaises(PermissionDenied): a.concluir(self.m1)
        a.concluir(self.coord); self.assertEqual(a.status, StatusAtividade.CONCLUIDA)
    def test_RF09_aprovar_conclui_a_atividade(self):
        a, e = self.entrega()
        av = EntregaService.avaliar_entrega(e, self.uc, Decisao.APROVADA)
        a.refresh_from_db(); self.assertEqual(a.status, StatusAtividade.CONCLUIDA); self.assertEqual(av.avaliador, self.coord)
    def test_RF09_ajustes_devolvem_a_atividade(self):
        a, e = self.entrega()
        EntregaService.avaliar_entrega(e, self.uc, Decisao.AJUSTES_SOLICITADOS, "falta a conclusão")
        a.refresh_from_db(); self.assertEqual(a.status, StatusAtividade.EM_ANDAMENTO)
    def test_RF09_ajustes_sem_parecer_nao_grava_nada(self):
        a, e = self.entrega()
        with self.assertRaises(ValidationError): EntregaService.avaliar_entrega(e, self.uc, Decisao.AJUSTES_SOLICITADOS, "")
        a.refresh_from_db(); self.assertEqual(a.status, StatusAtividade.EM_REVISAO); self.assertEqual(Avaliacao.objects.count(), 0)
    def test_RF09_membro_nao_avalia(self):
        a, e = self.entrega()
        with self.assertRaises(PermissionDenied): EntregaService.avaliar_entrega(e, self.u2, Decisao.APROVADA)
    def test_RF09_coordenador_de_outro_projeto_nao_avalia(self):
        a, e = self.entrega()
        with self.assertRaises(PermissionDenied): EntregaService.avaliar_entrega(e, self.uo, Decisao.APROVADA)
    def test_RF09_nao_avalia_duas_vezes(self):
        a, e = self.entrega(); EntregaService.avaliar_entrega(e, self.uc, Decisao.APROVADA)
        with self.assertRaises(ValidationError): EntregaService.avaliar_entrega(e, self.uc, Decisao.APROVADA)
    def test_RF09_so_a_entrega_mais_recente(self):
        a, e1 = self.entrega()
        EntregaService.avaliar_entrega(e1, self.uc, Decisao.AJUSTES_SOLICITADOS, "ajustar")
        a.refresh_from_db(); AtividadeService.submeter_entrega(a, self.u1, "v2", [LINK("https://y.com")])
        e2 = a.entregas.order_by("-pk").first()
        with self.assertRaises(ValidationError): EntregaService.avaliar_entrega(e1, self.uc, Decisao.APROVADA)
        EntregaService.avaliar_entrega(e2, self.uc, Decisao.APROVADA)
        a.refresh_from_db(); self.assertEqual(a.status, StatusAtividade.CONCLUIDA)
    def test_RF09_decisao_invalida(self):
        a, e = self.entrega()
        with self.assertRaises(ValidationError): EntregaService.avaliar_entrega(e, self.uc, "TALVEZ")
