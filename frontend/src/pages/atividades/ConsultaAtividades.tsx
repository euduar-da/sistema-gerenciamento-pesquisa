import { useEffect, useMemo, useState } from 'react'
import { AlertTriangle, Filter } from 'lucide-react'
import { Link } from 'react-router-dom'

import {
  listarAtividades,
  type FiltrosAtividade,
} from '../../services/atividades'
import { mensagemErroProjeto } from '../../services/projetos'
import { prioridadesAtividade, type Atividade } from '../../types/atividade'
import { rotulosAtividade } from '../../types/dashboard'

import './ConsultaAtividades.css'

const formatoPrazo = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC' })

const filtrosVazios: FiltrosAtividade = {
  status: '',
  prioridade: '',
  responsavel: '',
  prazo_de: '',
  prazo_ate: '',
  atrasada: false,
}

// RF10: consulta de todas as atividades do projeto com filtros.
export function ConsultaAtividades({
  projetoId,
  versao,
}: {
  projetoId: number
  versao: number
}) {
  const [filtros, setFiltros] = useState<FiltrosAtividade>(filtrosVazios)
  const [atividades, setAtividades] = useState<Atividade[] | null>(null)
  const [todas, setTodas] = useState<Atividade[]>([])
  const [erro, setErro] = useState('')

  // Lista sem filtros: usada para montar as opções de responsável.
  useEffect(() => {
    const controller = new AbortController()

    listarAtividades(String(projetoId), controller.signal)
      .then(lista => {
        if (!controller.signal.aborted) setTodas(lista)
      })
      .catch(() => {})

    return () => controller.abort()
  }, [projetoId, versao])

  // Lista filtrada (os filtros são aplicados pela API).
  useEffect(() => {
    const controller = new AbortController()

    listarAtividades(String(projetoId), controller.signal, filtros)
      .then(lista => {
        if (!controller.signal.aborted) {
          setAtividades(lista)
          setErro('')
        }
      })
      .catch(falha => {
        if (!controller.signal.aborted) setErro(mensagemErroProjeto(falha))
      })

    return () => controller.abort()
  }, [projetoId, versao, filtros])

  const responsaveis = useMemo(() => {
    const porId = new Map<number, string>()

    todas.forEach(atividade =>
      atividade.responsaveis.forEach(membro => porId.set(membro.id, membro.nome)),
    )

    return [...porId.entries()].sort((a, b) => a[1].localeCompare(b[1]))
  }, [todas])

  function alterar<K extends keyof FiltrosAtividade>(
    campo: K,
    valor: FiltrosAtividade[K],
  ) {
    setFiltros(atuais => ({ ...atuais, [campo]: valor }))
  }

  const temFiltro = Object.entries(filtros).some(
    ([, valor]) => valor !== '' && valor !== false && valor !== undefined,
  )

  return (
    <div className="home-card consulta-atividades">
      <div className="home-secao-cabecalho">
        <h3>Atividades do projeto</h3>
        {atividades && (
          <span className="home-muted">
            {atividades.length} {atividades.length === 1 ? 'atividade' : 'atividades'}
          </span>
        )}
      </div>

      <form
        className="consulta-filtros"
        aria-label="Filtros de atividades"
        onSubmit={evento => evento.preventDefault()}
      >
        <label>
          Status
          <select
            value={filtros.status}
            onChange={evento => alterar('status', evento.target.value)}
          >
            <option value="">Todos</option>
            {Object.entries(rotulosAtividade).map(([valor, rotulo]) => (
              <option key={valor} value={valor}>{rotulo}</option>
            ))}
          </select>
        </label>

        <label>
          Responsável
          <select
            value={filtros.responsavel}
            onChange={evento => alterar('responsavel', evento.target.value)}
          >
            <option value="">Todos</option>
            {responsaveis.map(([id, nome]) => (
              <option key={id} value={id}>{nome}</option>
            ))}
          </select>
        </label>

        <label>
          Prioridade
          <select
            value={filtros.prioridade}
            onChange={evento => alterar('prioridade', evento.target.value)}
          >
            <option value="">Todas</option>
            {Object.entries(prioridadesAtividade).map(([valor, rotulo]) => (
              <option key={valor} value={valor}>{rotulo}</option>
            ))}
          </select>
        </label>

        <label>
          Prazo a partir de
          <input
            type="date"
            value={filtros.prazo_de}
            onChange={evento => alterar('prazo_de', evento.target.value)}
          />
        </label>

        <label>
          Prazo até
          <input
            type="date"
            value={filtros.prazo_ate}
            onChange={evento => alterar('prazo_ate', evento.target.value)}
          />
        </label>

        <label className="consulta-checkbox">
          <input
            type="checkbox"
            checked={!!filtros.atrasada}
            onChange={evento => alterar('atrasada', evento.target.checked)}
          />
          Somente atrasadas
        </label>

        {temFiltro && (
          <button
            type="button"
            className="home-acao"
            onClick={() => setFiltros(filtrosVazios)}
          >
            <Filter size={15} aria-hidden="true" />
            Limpar filtros
          </button>
        )}
      </form>

      {erro && <p className="erro" role="alert">{erro}</p>}
      {!atividades && !erro && <p role="status">Carregando atividades…</p>}

      {atividades?.length === 0 && (
        <p className="home-muted">
          {temFiltro
            ? 'Nenhuma atividade encontrada com esses filtros.'
            : 'Nenhuma atividade cadastrada neste projeto.'}
        </p>
      )}

      {!!atividades?.length && (
        <ul className="home-registros">
          {atividades.map(atividade => (
            <li key={atividade.id}>
              <strong>
                <Link to={`/projetos/${projetoId}/atividades/${atividade.id}`}>
                  {atividade.titulo}
                </Link>
              </strong>
              <span>
                {atividade.status_display} · Prazo{' '}
                {formatoPrazo.format(new Date(atividade.prazo))} · Prioridade{' '}
                {atividade.prioridade_display}
              </span>
              <span>
                Responsáveis:{' '}
                {atividade.responsaveis
                  .filter(membro => membro.ativo)
                  .map(membro => membro.nome)
                  .join(', ') || '—'}
              </span>
              {atividade.atrasada && (
                <span className="consulta-atrasada">
                  <AlertTriangle size={14} aria-hidden="true" /> Atrasada
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
