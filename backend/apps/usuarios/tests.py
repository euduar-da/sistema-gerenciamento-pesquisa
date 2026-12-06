from django.test import TestCase
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .services import CredenciaisInvalidas, UsuarioService

Usuario = get_user_model()

SENHA = "Senha#Forte2026"

DADOS = {
    "nome": "Ana Souza",
    "email": "ana@exemplo.com",
    "cpf": "52998224725",
    "link_lattes": "https://lattes.cnpq.br/123",
    "titulacao": "Doutora",
    "instituicao_origem": "UFRN",
    "password1": SENHA,
    "password2": SENHA,
}


def criar_usuario(email="u@exemplo.com", cpf="11144477735", **extra):
    return Usuario.objects.create_user(
        email,
        SENHA,
        nome="Usuário",
        cpf=cpf,
        link_lattes="https://lattes.cnpq.br/1",
        **extra
    )


class UsuarioServiceTests(TestCase):

    def test_cadastrar_cria_usuario_com_senha_criptografada(self):
        usuario = UsuarioService.cadastrar(dict(DADOS))

        self.assertEqual(usuario.email, "ana@exemplo.com")
        self.assertNotEqual(usuario.password, SENHA)
        self.assertTrue(usuario.check_password(SENHA))

    def test_cadastrar_normaliza_email_e_cpf(self):
        dados = dict(DADOS, email="  ANA@Exemplo.com ", cpf="529.982.247-25")
        usuario = UsuarioService.cadastrar(dados)

        self.assertEqual(usuario.email, "ana@exemplo.com")
        self.assertEqual(usuario.cpf, "52998224725")

    def test_cadastrar_titulacao_e_instituicao_sao_opcionais(self):
        dados = dict(DADOS)
        del dados["titulacao"]
        del dados["instituicao_origem"]

        usuario = UsuarioService.cadastrar(dados)

        self.assertEqual(usuario.titulacao, "")

    def test_cadastrar_exige_lattes(self):
        with self.assertRaises(ValidationError):
            UsuarioService.cadastrar(dict(DADOS, link_lattes=""))

    def test_cadastrar_exige_cpf(self):
        with self.assertRaises(ValidationError):
            UsuarioService.cadastrar(dict(DADOS, cpf=""))

    def test_cadastrar_cpf_precisa_ter_11_digitos(self):
        with self.assertRaises(ValidationError):
            UsuarioService.cadastrar(dict(DADOS, cpf="123"))

    def test_cadastrar_recusa_email_repetido_sem_diferenciar_maiusculas(self):
        UsuarioService.cadastrar(dict(DADOS))

        with self.assertRaisesMessage(ValidationError, "e-mail"):
            UsuarioService.cadastrar(
                dict(DADOS, email="ANA@EXEMPLO.COM", cpf="11144477735")
            )

    def test_cadastrar_recusa_cpf_repetido_mesmo_com_pontuacao(self):
        UsuarioService.cadastrar(dict(DADOS))

        with self.assertRaisesMessage(ValidationError, "CPF"):
            UsuarioService.cadastrar(
                dict(DADOS, email="outra@exemplo.com", cpf="529.982.247-25")
            )

    def test_cadastrar_recusa_confirmacao_diferente(self):
        with self.assertRaises(ValidationError):
            UsuarioService.cadastrar(dict(DADOS, password2="outra"))

    def test_cadastrar_recusa_senha_fraca(self):
        with self.assertRaises(ValidationError):
            UsuarioService.cadastrar(
                dict(DADOS, password1="12345678", password2="12345678")
            )

    def test_autenticar_aceita_email_em_qualquer_caixa(self):
        criar_usuario("u@exemplo.com")

        usuario = UsuarioService.autenticar(None, " U@Exemplo.com ", SENHA)

        self.assertEqual(usuario.email, "u@exemplo.com")

    def test_autenticar_recusa_senha_errada(self):
        criar_usuario()

        with self.assertRaises(CredenciaisInvalidas):
            UsuarioService.autenticar(None, "u@exemplo.com", "errada")

    def test_autenticar_recusa_conta_inativa(self):
        criar_usuario(is_active=False)

        with self.assertRaises(CredenciaisInvalidas):
            UsuarioService.autenticar(None, "u@exemplo.com", SENHA)

    def test_editar_perfil_altera_campos_permitidos(self):
        usuario = criar_usuario()

        UsuarioService.editar_perfil(
            usuario,
            {"nome": "Novo Nome", "cpf": "529.982.247-25"}
        )
        usuario.refresh_from_db()

        self.assertEqual(usuario.nome, "Novo Nome")
        self.assertEqual(usuario.cpf, "52998224725")

    def test_editar_perfil_nao_altera_email_nem_senha(self):
        usuario = criar_usuario()

        for campo in ("email", "password", "is_staff"):
            with self.assertRaises(ValidationError):
                UsuarioService.editar_perfil(usuario, {campo: "x"})

    def test_editar_perfil_recusa_cpf_de_outro_usuario(self):
        criar_usuario("a@exemplo.com", cpf="52998224725")
        usuario = criar_usuario("b@exemplo.com", cpf="11144477735")

        with self.assertRaisesMessage(ValidationError, "CPF"):
            UsuarioService.editar_perfil(usuario, {"cpf": "52998224725"})

    def test_editar_perfil_mantem_lattes_obrigatorio(self):
        usuario = criar_usuario()

        with self.assertRaises(ValidationError):
            UsuarioService.editar_perfil(usuario, {"link_lattes": ""})


class UsuarioApiTests(TestCase):

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    def csrf(self):
        resposta = self.client.get(reverse("usuarios-sessao"))
        return resposta.cookies["csrftoken"].value

    def post(self, rota, dados=None, usar_csrf=True):
        cabecalhos = {}
        if usar_csrf:
            cabecalhos["HTTP_X_CSRFTOKEN"] = self.csrf()

        return self.client.post(
            reverse(rota),
            urlencode(dados or {}),
            content_type="application/x-www-form-urlencoded",
            **cabecalhos
        )


    def test_sessao_sem_login_retorna_usuario_nulo_e_define_cookie_csrf(self):
        resposta = self.client.get(reverse("usuarios-sessao"))

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"usuario": None})
        self.assertIn("csrftoken", resposta.cookies)


    def test_cadastro_cria_conta(self):
        resposta = self.post("usuarios-cadastro", DADOS)

        self.assertEqual(resposta.status_code, 201)
        self.assertTrue(Usuario.objects.filter(email="ana@exemplo.com").exists())
        self.assertNotIn("password", resposta.json()["usuario"])

    def test_cadastro_campo_obrigatorio_ausente_retorna_mensagem(self):
        dados = dict(DADOS)
        del dados["cpf"]

        resposta = self.post("usuarios-cadastro", dados)

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("CPF", resposta.json()["mensagem"])

    def test_cadastro_email_repetido_retorna_mensagem(self):
        self.post("usuarios-cadastro", DADOS)

        resposta = self.post(
            "usuarios-cadastro", dict(DADOS, cpf="11144477735")
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(
            resposta.json()["mensagem"], "Já existe uma conta com este e-mail."
        )

    def test_cadastro_senha_fraca_retorna_mensagem_em_portugues(self):
        resposta = self.post(
            "usuarios-cadastro",
            dict(DADOS, password1="12345678", password2="12345678")
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertNotIn("This password", resposta.json()["mensagem"])


    def test_entrar_com_credenciais_corretas(self):
        criar_usuario()

        resposta = self.post(
            "usuarios-entrar", {"email": "u@exemplo.com", "senha": SENHA}
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["usuario"]["email"], "u@exemplo.com")

        sessao = self.client.get(reverse("usuarios-sessao")).json()
        self.assertEqual(sessao["usuario"]["email"], "u@exemplo.com")

    def test_entrar_com_senha_errada(self):
        criar_usuario()

        resposta = self.post(
            "usuarios-entrar", {"email": "u@exemplo.com", "senha": "errada"}
        )

        self.assertEqual(resposta.status_code, 401)
        self.assertEqual(
            resposta.json()["mensagem"], "E-mail ou senha inválidos."
        )

    def test_entrar_nao_revela_se_o_email_existe(self):
        criar_usuario()

        existente = self.post(
            "usuarios-entrar", {"email": "u@exemplo.com", "senha": "errada"}
        )
        inexistente = self.post(
            "usuarios-entrar", {"email": "x@exemplo.com", "senha": "errada"}
        )

        self.assertEqual(existente.json(), inexistente.json())

    def test_sair_encerra_a_sessao(self):
        criar_usuario()
        self.post("usuarios-entrar", {"email": "u@exemplo.com", "senha": SENHA})

        resposta = self.post("usuarios-sair")

        self.assertEqual(resposta.status_code, 204)
        sessao = self.client.get(reverse("usuarios-sessao")).json()
        self.assertIsNone(sessao["usuario"])

    def test_sair_logado_exige_token_csrf(self):
        criar_usuario()
        self.post("usuarios-entrar", {"email": "u@exemplo.com", "senha": SENHA})

        resposta = self.post("usuarios-sair", usar_csrf=False)

        self.assertEqual(resposta.status_code, 403)

    def test_sair_sem_sessao_nao_e_erro(self):
        resposta = self.post("usuarios-sair")

        self.assertEqual(resposta.status_code, 204)


    def test_perfil_exige_login(self):
        resposta = self.client.get(reverse("usuarios-perfil"))

        self.assertEqual(resposta.status_code, 403)

    def test_perfil_retorna_e_altera_dados_do_proprio_usuario(self):
        criar_usuario()
        self.post("usuarios-entrar", {"email": "u@exemplo.com", "senha": SENHA})

        resposta = self.client.get(reverse("usuarios-perfil"))
        self.assertEqual(resposta.json()["email"], "u@exemplo.com")

        resposta = self.client.patch(
            reverse("usuarios-perfil"),
            urlencode({"titulacao": "Mestre"}),
            content_type="application/x-www-form-urlencoded",
            HTTP_X_CSRFTOKEN=self.csrf(),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["titulacao"], "Mestre")

    def test_perfil_ignora_tentativa_de_trocar_email(self):
        criar_usuario()
        self.post("usuarios-entrar", {"email": "u@exemplo.com", "senha": SENHA})

        resposta = self.client.patch(
            reverse("usuarios-perfil"),
            urlencode({"email": "outro@exemplo.com"}),
            content_type="application/x-www-form-urlencoded",
            HTTP_X_CSRFTOKEN=self.csrf(),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["email"], "u@exemplo.com")

class UsuarioAdminTests(TestCase):

    def test_admin_lista_e_abre_formulario_de_usuario(self):
        admin = Usuario.objects.create_superuser(
            "admin@exemplo.com", SENHA,
            nome="Admin", cpf="52998224725",
            link_lattes="https://lattes.cnpq.br/9",
        )
        self.client.force_login(admin)

        for rota, args in (
            ("admin:usuarios_usuario_changelist", ()),
            ("admin:usuarios_usuario_add", ()),
            ("admin:usuarios_usuario_change", (admin.pk,)),
        ):
            resposta = self.client.get(reverse(rota, args=args))
            self.assertEqual(resposta.status_code, 200, rota)