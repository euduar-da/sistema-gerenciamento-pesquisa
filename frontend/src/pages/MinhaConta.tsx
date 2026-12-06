import { useState } from 'react'
import { Link, LogOut } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { mensagemDeErro } from '../services/auth'

export function MinhaConta() {
  const { usuario, verificando, falhaDeConexao, sair } = useAuth()
  const [erro, setErro] = useState('')
  const [saindo, setSaindo] = useState(false)
  if (verificando) return <p role="status">Consultando sua sessão…</p>
  if (falhaDeConexao) return (
    <>
      <h1>Conexão indisponível</h1>
      <p className="subtitulo">Não foi possível verificar sua sessão.</p>
      <button className="primario" onClick={() => window.location.reload()}>Tentar novamente</button>
    </>
  )
  if (!usuario) return <Navigate to="/entrar" replace />

  async function encerrar() {
    setSaindo(true)
    setErro('')
    try { await sair() }
    catch (e) { setErro(mensagemDeErro(e)) }
    finally { setSaindo(false) }
  }

  return (
    <>
      <h1>Minha conta</h1>
      <p className="subtitulo">Você está conectado ao Projeto em Curso.</p>
      <dl className="perfil">
        <dt>Nome</dt><dd>{usuario.nome}</dd>
        <dt>E-mail</dt><dd>{usuario.email}</dd>
      </dl>
      {erro && <p role="alert" className="erro">{erro}</p>}
      <Link className="primario" to="/projetos/novo">Novo projeto</Link>
      <button className="primario" onClick={encerrar} disabled={saindo}><LogOut size={18} />{saindo ? 'Saindo…' : 'Sair da conta'}</button>
    </>
  )
}
