import { useEffect, useState } from 'react'
import { FolderOpen, FolderPlus, LogOut, UserRound } from 'lucide-react'
import { Link, Navigate } from 'react-router-dom'

import marca from '../../assets/marca.svg'
import { useAuth } from '../../hooks/useAuth'
import { listarProjetosHome } from '../../services/dashboard'
import type { ProjetoHome } from '../../types/dashboard'
import { PainelProjeto } from './PainelProjeto'
import './Home.css'

function ProjetosHome() {
  const [projetos, setProjetos] = useState<ProjetoHome[] | null>(null)
  const [selecionado, setSelecionado] = useState<number | null>(null)
  const [erro, setErro] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    listarProjetosHome(controller.signal)
      .then(dados => {
        if (!controller.signal.aborted) setProjetos(dados)
      })
      .catch(() => {
        if (!controller.signal.aborted) setErro(true)
      })

    return () => controller.abort()
  }, [])

  const projeto = projetos?.find(item => item.id === selecionado) ?? projetos?.[0]

  return (
    <>
      <section className="home-projetos" aria-labelledby="titulo-projetos">
        <h2 id="titulo-projetos">Meus projetos</h2>

        {erro && (
          <p className="erro" role="alert">
            Não foi possível carregar seus projetos. Atualize a página para tentar novamente.
          </p>
        )}

        {!projetos && !erro && <p role="status">Carregando projetos…</p>}

        {projetos?.length === 0 && (
          <div className="home-card home-vazio">
            <FolderOpen size={26} aria-hidden="true" />
            <p>Você ainda não participa de nenhum projeto.</p>
          </div>
        )}

        <div className="home-projetos-grid">
          {projetos?.map(item => (
            <button
              className="home-card home-projeto"
              key={item.id}
              type="button"
              aria-pressed={item.id === projeto?.id}
              onClick={() => setSelecionado(item.id)}
            >
              <span className="home-papel">{item.papel}</span>
              <strong>{item.titulo}</strong>
              <span className="home-resumo">{item.resumo}</span>
              <span className="home-muted">{item.status}</span>
            </button>
          ))}
        </div>
      </section>
    {projeto?.pode_gerenciar && (
    <div>
        <Link className="gestao-botao" to={`/projetos/${projeto.id}/editar`}>
        Gerenciar projeto
        </Link>
    </div>
    )}

    {projeto && <PainelProjeto key={projeto.id} projeto={projeto} />}
    </>
  )
}

export function Home() {
  const { usuario, verificando, falhaDeConexao, sair } = useAuth()
  const [saindo, setSaindo] = useState(false)
  const [erro, setErro] = useState('')

  if (verificando) {
    return <main className="home-largura"><p role="status">Consultando sua sessão…</p></main>
  }

  if (falhaDeConexao) {
    return (
      <main className="home-largura">
        <p role="alert">Sessão indisponível. Atualize a página para tentar novamente.</p>
      </main>
    )
  }

  if (!usuario) return <Navigate to="/entrar" replace />

  async function encerrarSessao() {
    setSaindo(true)
    setErro('')

    try {
      await sair()
    } catch {
      setErro('Não foi possível sair. Tente novamente.')
    } finally {
      setSaindo(false)
    }
  }

  return (
    <div className="home">
      <header className="home-topo">
        <div className="home-largura home-topo-conteudo">
          <Link to="/home" className="home-marca">
            <img src={marca} width={37} height={37} alt="" />
            Pesquisa em Curso
          </Link>

          <nav className="home-menu" aria-label="Conta">
            <Link to="/conta">
              <UserRound size={17} aria-hidden="true" /> Meu perfil
            </Link>
            <button type="button" disabled={saindo} onClick={encerrarSessao}>
              <LogOut size={17} aria-hidden="true" /> {saindo ? 'Saindo…' : 'Sair'}
            </button>
          </nav>
        </div>
      </header>

      <main className="home-largura home-conteudo">
        {erro && <p className="erro" role="alert">{erro}</p>}

        <section className="home-destaque">
          <div>
            <h1>Olá, {usuario.nome.split(' ')[0]}</h1>
            <p>Acompanhe seus projetos, prazos e entregas.</p>
          </div>

        <Link className="home-criar" to="/projetos/novo">
        <FolderPlus size={20} aria-hidden="true" /> Novo projeto
        </Link>
        </section>

        <ProjetosHome key={usuario.id} />
      </main>
    </div>
  )
}