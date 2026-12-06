import { useEffect, useState, type FormEvent } from 'react'
import { AtividadesProjeto } from '../atividades/AtividadesProjeto'
import {
  Link,
  Navigate,
  useLocation,
  useNavigate,
  useParams,
} from 'react-router-dom'

import { useAuth } from '../../hooks/useAuth'
import {
  adicionarMembro,
  alterarPapel,
  editarProjeto,
  encerrarProjeto,
  excluirProjeto,
  listarMembros,
  mensagemErroProjeto,
  obterProjeto,
  removerMembro,
} from '../../services/projetos'
import type {
  MembroProjeto,
  PapelEquipe,
  ProjetoCriado,
} from '../../types/projeto'

import './NovoProjeto.css'
import './GestaoProjeto.css'

const campos = [
  { nome: 'titulo', rotulo: 'Título', tipo: 'text' },
  { nome: 'resumo', rotulo: 'Resumo', tipo: 'textarea' },
  { nome: 'objetivos', rotulo: 'Objetivos', tipo: 'textarea' },
  { nome: 'data_inicio', rotulo: 'Data de início', tipo: 'date' },
  {
    nome: 'data_prevista_termino',
    rotulo: 'Data prevista de término',
    tipo: 'date',
  },
] as const

function OpcoesPapel() {
  return (
    <>
      <option value="MEMBRO">Membro</option>
      <option value="COORDENADOR">Coordenador</option>
    </>
  )
}

function GestaoProjeto({ id, usuarioId }: { id: string; usuarioId: number }) {
  const navegar = useNavigate()
  const { state } = useLocation()

  const [projeto, setProjeto] = useState<ProjetoCriado | null>(null)
  const [equipe, setEquipe] = useState<MembroProjeto[]>([])
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState(state?.criado ? 'Projeto criado.' : '')
  const [ocupado, setOcupado] = useState(false)

    useEffect(() => {
        const controller = new AbortController()

        Promise.all([
        obterProjeto(id, controller.signal),
        listarMembros(id, controller.signal),
        ])
        .then(([dadosProjeto, membros]) => {
            if (!controller.signal.aborted) {
            setProjeto(dadosProjeto)
            setEquipe(membros)
            }
        })
        .catch(erro => {
            if (!controller.signal.aborted) {
            setErro(mensagemErroProjeto(erro))
            }
        })

        return () => controller.abort()
    }, [id])

    useEffect(() => {
    if (!sucesso) return

    const temporizador = window.setTimeout(() => setSucesso(''), 5000)

    return () => window.clearTimeout(temporizador)
    }, [sucesso])
  async function executar(operacao: () => Promise<void>) {
    setOcupado(true)
    setErro('')
    setSucesso('')

    try {
      await operacao()
    } catch (erro) {
      setErro(mensagemErroProjeto(erro))
    } finally {
      setOcupado(false)
    }
  }

  function salvarDados(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const dados = new FormData(evento.currentTarget)

    void executar(async () => {
      const atualizado = await editarProjeto(id, dados)
      setProjeto(atualizado)
      setSucesso('Dados do projeto salvos.')
    })
  }

  function incluirMembro(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const formulario = evento.currentTarget
    const dados = new FormData(formulario)
    const email = String(dados.get('email') ?? '').trim()
    const papel = dados.get('papel') as PapelEquipe

    void executar(async () => {
      const membro = await adicionarMembro(id, email, papel)
      setEquipe(atual => [...atual, membro])
      formulario.reset()
      setSucesso('Participante adicionado.')
    })
  }

  function salvarPapel(
    evento: FormEvent<HTMLFormElement>,
    membro: MembroProjeto,
  ) {
    evento.preventDefault()
    const dados = new FormData(evento.currentTarget)
    const papel = dados.get('papel') as PapelEquipe

    void executar(async () => {
      const atualizado = await alterarPapel(id, membro.id, papel)

      if (atualizado.usuario_id === usuarioId && atualizado.papel === 'MEMBRO') {
        navegar('/home', { replace: true })
        return
      }

      setEquipe(atual =>
        atual.map(item => item.id === atualizado.id ? atualizado : item),
      )
      setSucesso('Papel atualizado.')
    })
  }

  function retirarMembro(membro: MembroProjeto) {
    if (!window.confirm(`Remover ${membro.nome} da equipe?`)) return

    void executar(async () => {
      await removerMembro(id, membro.id)

      if (membro.usuario_id === usuarioId) {
        navegar('/home', { replace: true })
        return
      }

      setEquipe(atual => atual.filter(item => item.id !== membro.id))
      setSucesso('Participante removido.')
    })
  }

  function encerrar() {
    if (!window.confirm('Encerrar este projeto?')) return

    void executar(async () => {
      const encerrado = await encerrarProjeto(id)
      setProjeto(encerrado)
      setSucesso('Projeto encerrado.')
    })
  }

  function excluir() {
    if (!window.confirm('Excluir este projeto, suas atividades e entregas?')) {
      return
    }

    void executar(async () => {
      await excluirProjeto(id)
      navegar('/home', { replace: true })
    })
  }

  if (!projeto) {
    return erro
      ? <p className="erro" role="alert">{erro}</p>
      : <p role="status">Carregando projeto…</p>
  }
  if (projeto.meu_papel !== 'COORDENADOR') {
    return <p role="alert">A edição está disponível para coordenadores do projeto.</p>
  }

  return (
    <div className="gestao-projeto" aria-busy={ocupado}>
      {erro && <p className="erro" role="alert">{erro}</p>}
    <div className={sucesso ? 'gestao-toast' : 'gestao-toast-inativo'}>
    <p role="status" aria-atomic="true">{sucesso}</p>

    {sucesso && (
        <button
        type="button"
        className="gestao-toast-fechar"
        aria-label="Fechar confirmação"
        onClick={() => setSucesso('')}
        >
        ×
        </button>
    )}
    </div>
      <section className="cartao" aria-labelledby="titulo-dados">
        <h1 id="titulo-dados">Dados do projeto</h1>
        <p className="subtitulo">
          Situação: {projeto.status === 'ATIVO' ? 'Ativo' : 'Encerrado'}
        </p>

        <form onSubmit={salvarDados}>
          <fieldset disabled={ocupado}>
            {campos.map(({ nome, rotulo, tipo }) => (
              <label className="campo" key={nome}>
                {rotulo}
                {tipo === 'textarea' ? (
                  <textarea
                    name={nome}
                    defaultValue={projeto[nome]}
                    rows={3}
                    required
                  />
                ) : (
                  <input
                    name={nome}
                    type={tipo}
                    defaultValue={projeto[nome]}
                    maxLength={nome === 'titulo' ? 255 : undefined}
                    required
                  />
                )}
              </label>
            ))}

            <button className="primario" type="submit">
              Salvar dados do projeto
            </button>
          </fieldset>
        </form>
      </section>

      <section className="cartao" aria-labelledby="titulo-equipe">
        <h2 id="titulo-equipe">Gerenciar equipe do projeto</h2>

        <form onSubmit={incluirMembro}>
          <fieldset disabled={ocupado}>
            <label className="campo">
              E-mail do usuário cadastrado
              <input type="email" name="email" required />
            </label>

            <label className="campo">
              Papel do novo participante
              <select name="papel">
                <OpcoesPapel />
              </select>
            </label>

            <button className="primario" type="submit">
              Adicionar participante
            </button>
          </fieldset>
        </form>

        <ul className="gestao-membros">
          {equipe.map(membro => (
            <li key={membro.id}>
              <div className="gestao-identidade">
                <strong>
                  {membro.nome}{membro.usuario_id === usuarioId ? ' (você)' : ''}
                </strong>
                <span>{membro.email}</span>
              </div>

              <form onSubmit={evento => salvarPapel(evento, membro)}>
                <fieldset className="gestao-acoes" disabled={ocupado}>
                  <select
                    key={membro.papel}
                    name="papel"
                    defaultValue={membro.papel}
                    aria-label={`Papel de ${membro.nome}`}
                  >
                    <OpcoesPapel />
                  </select>

                  <button className="gestao-botao" type="submit">
                    Salvar papel
                  </button>

                  <button
                    className="gestao-botao gestao-perigo"
                    type="button"
                    onClick={() => retirarMembro(membro)}
                  >
                    Remover
                  </button>
                </fieldset>
              </form>
            </li>
          ))}
        </ul>
      </section>
          <AtividadesProjeto
        projetoId={id}
        equipe={equipe}
        dataInicio={projeto.data_inicio}
        dataTermino={projeto.data_prevista_termino}
        bloqueado={ocupado}
      />
       <section className="cartao" aria-labelledby="titulo-acoes">
          
        <h2 id="titulo-acoes">Encerramento e exclusão</h2>

        <div className="gestao-acoes">
          {projeto.status === 'ATIVO' && (
            <button
              className="gestao-botao"
              type="button"
              disabled={ocupado}
              onClick={encerrar}
            >
              Encerrar projeto
            </button>
          )}

          <button
            className="gestao-botao gestao-perigo"
            type="button"
            disabled={ocupado}
            onClick={excluir}
          >
            Excluir projeto
          </button>
        </div>
      </section>
    </div>
  )
}

export function EditarProjeto() {
  const { id } = useParams()
  const { usuario, verificando, falhaDeConexao } = useAuth()

  if (!verificando && !falhaDeConexao && !usuario) {
    return <Navigate to="/entrar" replace />
  }

  return (
    <main className="novo-projeto">
<header className="projeto-cabecalho">
  <Link className="voltar" to="/home">← Página Home</Link>
  <h1>Edição de projetos</h1>
</header>
      {verificando && <p role="status">Consultando sua sessão…</p>}

      {falhaDeConexao && (
        <p role="alert">Não foi possível verificar a sessão.</p>
      )}

      {usuario && id && <GestaoProjeto key={id} id={id} usuarioId={usuario.id} />}
    </main>
  )
}