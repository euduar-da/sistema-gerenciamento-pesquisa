import { useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Link2, LockKeyhole, Mail, UserRound } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { Campo } from '../components/Campo'
import { cadastrar, mensagemDeErro } from '../services/auth'

export function Cadastro() {
  const navegar = useNavigate()
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const dados = new FormData(event.currentTarget)
    const password1 = String(dados.get('password1'))
    const password2 = String(dados.get('password2'))
    if (password1 !== password2) {
      setErro('A confirmação precisa ser igual à senha.')
      return
    }
    setErro('')
    setEnviando(true)
    try {
      await cadastrar({
        nome: String(dados.get('nome')).trim(),
        email: String(dados.get('email')).trim(),
        lattes: String(dados.get('lattes')).trim(),
        password1, password2,
      })
      navegar('/entrar', { replace: true, state: { cadastrado: true } })
    } catch (e) {
      setErro(mensagemDeErro(e))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <Link className="voltar" to="/entrar"><ArrowLeft size={16} />Voltar ao login</Link>
      <h1>Criar conta</h1>
      <p className="subtitulo">Cadastre seus dados para acessar o sistema.</p>
      <form onSubmit={enviar}>
        <Campo rotulo="Nome" icone={UserRound} name="nome" autoComplete="name" maxLength={150} required />
        <Campo rotulo="E-mail" icone={Mail} name="email" type="email" autoComplete="email" required />
        <Campo rotulo="Link do currículo Lattes" icone={Link2} name="lattes" type="url" placeholder="https://lattes.cnpq.br/…" required />
        <Campo rotulo="Senha" icone={LockKeyhole} name="password1" type="password" autoComplete="new-password" required />
        <Campo rotulo="Confirmação da senha" icone={LockKeyhole} name="password2" type="password" autoComplete="new-password" required />
        {erro && <p role="alert" className="erro">{erro}</p>}
        <button className="primario" disabled={enviando}>{enviando ? 'Criando conta…' : 'Criar conta'}<ArrowRight size={18} /></button>
      </form>
    </>
  )
}
