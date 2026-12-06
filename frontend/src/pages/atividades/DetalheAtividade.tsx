import { useEffect, useState } from 'react'
import { AlertTriangle, Play } from 'lucide-react'
import { Link, Navigate, useParams } from 'react-router-dom'

import { useAuth } from '../../hooks/useAuth'
import {
  atualizarStatusAtividade,
  obterAtividade,
} from '../../services/atividades'
import { mensagemErroProjeto } from '../../services/projetos'
import type { Atividade } from '../../types/atividade'

import '../projetos/NovoProjeto.css'
import '../projetos/GestaoProjeto.css'
import './DetalheAtividade.css'

const formatoPrazo = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC' })

function ConteudoAtividade({
  projetoId,
  atividadeId,
}: {
  projetoId: string
  atividadeId: number
}) {
  const [atividade, setAtividade] = useState<Atividade | null>(null)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [ocupado, setOcupado] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    obterAtividade(projetoId, atividadeId, controller.signal)
      .then(dados => {
        if (!controller.signal.aborted) setAtividade(dados)
      })
      .catch(falha => {
        if (!controller.signal.aborted) setErro(mensagemErroProjeto(falha))
      })

    return () => controller.abort()
  }, [projetoId, atividadeId])

  // RF07: o responsável inicia a atividade.
  async function iniciar() {
    setOcupado(true)
    setErro('')
    setSucesso('')

    try {
      const atualizada = await atualizarStatusAtividade(
        projetoId,
        atividadeId,
        'EM_ANDAMENTO',
      )
      setAtividade(atualizada)
      setSucesso('Atividade iniciada.')
    } catch (falha) {
      setErro(mensagemErroProjeto(falha))
    } finally {
      setOcupado(false)
    }
  }

  if (!atividade) {
    return erro
      ? <p className="erro" role="alert">{erro}</p>
      : <p role="status">Carregando atividade…</p>
  }

  const responsaveisAtivos = atividade.responsaveis.filter(membro => membro.ativo)
  const podeIniciar = atividade.sou_responsavel && atividade.status === 'PENDENTE'

  return (
    <div className="gestao-projeto" aria-busy={ocupado}>
      {erro && <p className="erro" role="alert">{erro}</p>}
      {sucesso && <p className="sucesso" role="status">{sucesso}</p>}

      <section className="cartao" aria-labelledby="titulo-atividade">
        <div className="atividade-detalhe-cabecalho">
          <h2 id="titulo-atividade">{atividade.titulo}</h2>
          <span className="atividade-situacao">{atividade.status_display}</span>
        </div>

        {atividade.atrasada && (
          <p className="atividade-alerta" role="note">
            <AlertTriangle size={17} aria-hidden="true" />
            Atividade atrasada: o prazo já passou.
          </p>
        )}

        <dl className="atividade-dados">
          <div>
            <dt>Prazo</dt>
            <dd>{formatoPrazo.format(new Date(atividade.prazo))}</dd>
          </div>
          <div>
            <dt>Prioridade</dt>
            <dd>{atividade.prioridade_display}</dd>
          </div>
          <div>
            <dt>Responsáveis</dt>
            <dd>
              {responsaveisAtivos.length > 0
                ? responsaveisAtivos.map(membro => membro.nome).join(', ')
                : 'Nenhum responsável ativo'}
            </dd>
          </div>
          <div>
            <dt>Sua participação</dt>
            <dd>
              {[
                atividade.sou_coordenador && 'Coordenador',
                atividade.sou_responsavel && 'Responsável',
              ].filter(Boolean).join(' e ') || 'Participante'}
            </dd>
          </div>
        </dl>

        <h3>Descrição</h3>
        <p className="atividade-texto">{atividade.descricao}</p>

        <h3>Critério de aceitação</h3>
        <p className="atividade-texto">{atividade.criterio_aceitacao}</p>

        {podeIniciar && (
          <div className="gestao-acoes">
            <button
              className="primario atividade-iniciar"
              type="button"
              disabled={ocupado}
              onClick={() => void iniciar()}
            >
              <Play size={17} aria-hidden="true" />
              {ocupado ? 'Iniciando…' : 'Iniciar atividade'}
            </button>
          </div>
        )}
      </section>

      {/* RF08 (submeter entrega) e RF09 (avaliar entrega) entram aqui. */}
    </div>
  )
}

export function DetalheAtividade() {
  const { projetoId, atividadeId } = useParams()
  const { usuario, verificando, falhaDeConexao } = useAuth()
  const idAtividade = Number(atividadeId)

  if (!verificando && !falhaDeConexao && !usuario) {
    return <Navigate to="/entrar" replace />
  }

  return (
    <main className="novo-projeto">
      <header className="projeto-cabecalho">
        <Link className="voltar" to="/home">← Página Home</Link>
        <h1>Atividade</h1>
      </header>

      {verificando && <p role="status">Consultando sua sessão…</p>}

      {falhaDeConexao && (
        <p role="alert">Não foi possível verificar a sessão.</p>
      )}

      {usuario && projetoId && Number.isInteger(idAtividade) && (
        <ConteudoAtividade
          key={`${projetoId}-${idAtividade}`}
          projetoId={projetoId}
          atividadeId={idAtividade}
        />
      )}

      {usuario && !Number.isInteger(idAtividade) && (
        <p className="erro" role="alert">Atividade inválida.</p>
      )}
    </main>
  )
}
