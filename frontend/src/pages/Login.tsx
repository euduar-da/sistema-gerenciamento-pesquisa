import { useState, type FormEvent } from 'react'
import { ChevronRight, KeyRound, LockKeyhole, LogIn, Mail } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { Campo } from '../components/Campo'
import { useAuth } from '../hooks/useAuth'
import { mensagemDeErro } from '../services/auth'

export function Login() {
  const { entrar, verificando } = useAuth()
  const { state } = useLocation()
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const dados = new FormData(event.currentTarget)
    setErro('')
    setEnviando(true)
    try {
      await entrar(String(dados.get('email')).trim(), String(dados.get('senha')))
    } catch (e) {
      setErro(mensagemDeErro(e))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <h1>Entrar</h1>
      <p className="subtitulo">Acesse sua conta do Pesquisa em Curso.</p>
      {state?.cadastrado && <p className="sucesso" role="status">Conta criada. Entre com seu e-mail e senha.</p>}
      <form onSubmit={enviar}>
        <Campo rotulo="E-mail" icone={Mail} name="email" type="email" autoComplete="username" placeholder="Seu e-mail cadastrado" required />
        <Campo rotulo="Senha" icone={LockKeyhole} name="senha" type="password" autoComplete="current-password" placeholder="Digite sua senha" required />
        {erro && <p role="alert" className="erro">{erro}</p>}
        <button className="primario" disabled={verificando || enviando}><LogIn size={19} />{enviando ? 'Entrando…' : 'Entrar'}</button>
      </form>
      <details className="ajuda">
        <summary><KeyRound size={17} />Esqueci minha senha</summary>
        <p>Peça à pessoa que administra o Pesquisa em Curso para redefinir a senha do seu e-mail cadastrado.</p>
      </details>
      <Link to="/cadastro" className="primeiro"><span>Primeiro acesso? <strong>Crie sua conta</strong></span><ChevronRight size={18} /></Link>
    </>
  )
}
