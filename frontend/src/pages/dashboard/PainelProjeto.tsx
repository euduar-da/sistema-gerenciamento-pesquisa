import { useEffect, useState, type ReactNode } from 'react'
import { Play } from 'lucide-react'
import { Link } from 'react-router-dom'
import { obterPainelProjeto } from '../../services/dashboard'
import { atualizarStatusAtividade } from '../../services/atividades'
import { mensagemErroProjeto } from '../../services/projetos'
import { ConsultaAtividades } from '../atividades/ConsultaAtividades'
import {
  rotulosAtividade,
  type LinhaAtividade,
  type PainelDados,
  type ProjetoHome,
  type StatusAtividade,
} from '../../types/dashboard'

const dataBR = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC' })
const dataHoraBR = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'short',
})
const numeroBR = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })

const situacoesEntrega: Record<string, string> = {
  APROVADA: 'Aprovada',
  AJUSTES_SOLICITADOS: 'Ajustes solicitados',
}

function ListaAtividades({
  titulo,
  dados,
  projetoId,
  acao,
}: {
  titulo: string
  dados: LinhaAtividade[]
  projetoId: number
  acao?: (atividade: LinhaAtividade) => ReactNode
}) {
  return (
    <div className="home-card">
      <h3>{titulo}</h3>
      {dados.length === 0 && <p className="home-muted">Nenhuma atividade nesta seção.</p>}

      <ul className="home-registros">
        {dados.map(atividade => (
          <li key={atividade.id}>
            <strong>
              <Link to={`/projetos/${projetoId}/atividades/${atividade.id}`}>
                {atividade.titulo}
              </Link>
            </strong>
            <span>
              {rotulosAtividade[atividade.status]} · Prazo{' '}
              {dataBR.format(new Date(atividade.prazo))}
            </span>
            {acao?.(atividade)}
          </li>
        ))}
      </ul>
    </div>
  )
}

export function PainelProjeto({ projeto }: { projeto: ProjetoHome }) {
  const [dados, setDados] = useState<PainelDados | null>(null)
  const [erro, setErro] = useState(false)
  const [versao, setVersao] = useState(0)
  const [iniciando, setIniciando] = useState<number | null>(null)
  const [erroAcao, setErroAcao] = useState('')
  const [sucessoAcao, setSucessoAcao] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    obterPainelProjeto(projeto.id, controller.signal)
      .then(resposta => {
        if (!controller.signal.aborted) setDados(resposta)
      })
      .catch(() => {
        if (!controller.signal.aborted) setErro(true)
      })

    return () => controller.abort()
  }, [projeto.id, versao])

  // RF07: o responsável inicia a atividade (Pendente → Em andamento).
  async function iniciar(atividade: LinhaAtividade) {
    setIniciando(atividade.id)
    setErroAcao('')
    setSucessoAcao('')

    try {
      await atualizarStatusAtividade(String(projeto.id), atividade.id, 'EM_ANDAMENTO')
      setSucessoAcao(`Atividade "${atividade.titulo}" iniciada.`)
      setVersao(atual => atual + 1)
    } catch (falha) {
      setErroAcao(mensagemErroProjeto(falha))
    } finally {
      setIniciando(null)
    }
  }

  function botaoIniciar(atividade: LinhaAtividade) {
    if (atividade.status !== 'PENDENTE') return null

    return (
      <button
        type="button"
        className="home-acao"
        disabled={iniciando !== null}
        onClick={() => void iniciar(atividade)}
      >
        <Play size={15} aria-hidden="true" />
        {iniciando === atividade.id ? 'Iniciando…' : 'Iniciar'}
      </button>
    )
  }

  return (
    <section className="home-painel" aria-labelledby="titulo-painel">
      <div className="home-secao-cabecalho">
        <h2 id="titulo-painel">{projeto.titulo}</h2>
        <span className="home-papel">{projeto.papel} · {projeto.status}</span>
      </div>

      {erro && (
        <p className="erro" role="alert">
          Não foi possível carregar o painel. Atualize a página para tentar novamente.
        </p>
      )}

      {erroAcao && <p className="erro" role="alert">{erroAcao}</p>}
      {sucessoAcao && <p className="sucesso" role="status">{sucessoAcao}</p>}

      {!dados && !erro && <p role="status">Carregando painel…</p>}

      {dados && (
        <>
          <div className="home-card">
            <div className="home-secao-cabecalho">
              <h3>Progresso do projeto</h3>
              <strong>{numeroBR.format(dados.percentual_progresso)}%</strong>
            </div>

            <progress
              aria-label="Atividades concluídas"
              value={dados.percentual_progresso}
              max={100}
            />

            <dl className="home-indicadores">
              {(Object.keys(rotulosAtividade) as StatusAtividade[]).map(status => (
                <div key={status}>
                  <dt>{rotulosAtividade[status]}</dt>
                  <dd>{dados.atividades_por_status[status]}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="home-duas-colunas">
            <ListaAtividades
              titulo="Minhas pendências"
              dados={dados.minhas_pendencias}
              projetoId={projeto.id}
              acao={botaoIniciar}
            />
            <ListaAtividades
              titulo="Atividades atrasadas"
              dados={dados.atividades_atrasadas}
              projetoId={projeto.id}
            />
          </div>

          {/* RF10: todas as atividades do projeto, com filtros. */}
          <ConsultaAtividades projetoId={projeto.id} versao={versao} />

          <div className="home-card">
            <h3>Histórico de entregas</h3>

            {dados.historico_entregas.length === 0 && (
              <p className="home-muted">Nenhuma entrega neste projeto.</p>
            )}

            <ul className="home-registros">
              {dados.historico_entregas.map(entrega => (
                <li key={entrega.id}>
                  <strong>{entrega.atividade}</strong>
                  <span>
                    {entrega.enviada_por} · {dataHoraBR.format(new Date(entrega.data_hora_envio))}
                  </span>
                  <span>
                    {entrega.decisao
                      ? situacoesEntrega[entrega.decisao] ?? entrega.decisao
                      : 'Em análise'}
                  </span>
                  {entrega.parecer && <p>{entrega.parecer}</p>}

                  <ul className="home-itens">
                    {entrega.itens.map(item => (
                      <li key={item.id}>
                        {/^(https?:\/\/|\/api\/dashboard\/itens\/)/i.test(item.url)
                          ? <a href={item.url} target="_blank" rel="noreferrer">{item.nome}</a>
                          : item.nome}
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          </div>
        </>
      )}
    </section>
  )
}
