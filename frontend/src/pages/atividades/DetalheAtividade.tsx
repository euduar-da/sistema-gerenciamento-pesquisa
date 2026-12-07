import {
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type FormEvent,
} from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Link2,
  Paperclip,
  Play,
  RotateCcw,
  Send,
  X,
} from 'lucide-react'
import { Link, Navigate, useParams } from 'react-router-dom'

import { useAuth } from '../../hooks/useAuth'
import {
  atualizarStatusAtividade,
  obterAtividade,
} from '../../services/atividades'
import {
  avaliarEntrega,
  listarEntregas,
  mensagemErroEntrega,
  submeterEntrega,
} from '../../services/entregas'
import { mensagemErroProjeto } from '../../services/projetos'
import type { Atividade } from '../../types/atividade'
import type { Entrega, LinkEntrega } from '../../types/entrega'

import '../projetos/NovoProjeto.css'
import '../projetos/GestaoProjeto.css'
import './DetalheAtividade.css'

const formatoPrazo = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC' })
const formatoDataHora = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'short',
})

// ---------------------------------------------------------------------------
// RF08: formulário de entrega (responsável, atividade em andamento)
// ---------------------------------------------------------------------------

function FormularioEntrega({
  ocupado,
  onEnviar,
}: {
  ocupado: boolean
  onEnviar: (
    descricao: string,
    arquivos: File[],
    links: LinkEntrega[],
  ) => Promise<boolean>
}) {
  const [descricao, setDescricao] = useState('')
  const [arquivos, setArquivos] = useState<File[]>([])
  const [links, setLinks] = useState<LinkEntrega[]>([])
  const [aviso, setAviso] = useState('')
  const seletorArquivos = useRef<HTMLInputElement>(null)

  function escolherArquivos(evento: ChangeEvent<HTMLInputElement>) {
    const novos = Array.from(evento.target.files ?? [])
    setArquivos(atuais => [...atuais, ...novos])
    evento.target.value = ''
    setAviso('')
  }

  function alterarLink(indice: number, campo: keyof LinkEntrega, valor: string) {
    setLinks(atuais =>
      atuais.map((link, i) => (i === indice ? { ...link, [campo]: valor } : link)),
    )
    setAviso('')
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    const linksPreenchidos = links
      .map(link => ({ nome: link.nome.trim(), endereco: link.endereco.trim() }))
      .filter(link => link.endereco)

    if (!descricao.trim()) {
      setAviso('Descreva o que foi realizado.')
      return
    }

    // RN06: pelo menos um arquivo ou link.
    if (arquivos.length === 0 && linksPreenchidos.length === 0) {
      setAviso('Anexe pelo menos um arquivo ou informe um link.')
      return
    }

    const enviado = await onEnviar(descricao.trim(), arquivos, linksPreenchidos)

    if (enviado) {
      setDescricao('')
      setArquivos([])
      setLinks([])
    }
  }

  return (
    <section className="cartao" aria-labelledby="titulo-enviar-entrega">
      <h2 id="titulo-enviar-entrega">Enviar entrega</h2>

      <form onSubmit={enviar}>
        <fieldset disabled={ocupado}>
          <label className="campo">
            O que foi realizado
            <textarea
              rows={4}
              value={descricao}
              onChange={evento => {
                setDescricao(evento.target.value)
                setAviso('')
              }}
              required
            />
          </label>

          <div className="entrega-anexos">
            <h3>Arquivos</h3>

            <input
              ref={seletorArquivos}
              type="file"
              multiple
              hidden
              onChange={escolherArquivos}
            />

            <button
              className="gestao-botao entrega-botao"
              type="button"
              onClick={() => seletorArquivos.current?.click()}
            >
              <Paperclip size={16} aria-hidden="true" />
              Adicionar arquivo
            </button>

            {arquivos.length > 0 && (
              <ul className="entrega-lista-anexos">
                {arquivos.map((arquivo, indice) => (
                  <li key={`${arquivo.name}-${indice}`}>
                    <span>{arquivo.name}</span>
                    <button
                      type="button"
                      aria-label={`Remover ${arquivo.name}`}
                      onClick={() =>
                        setArquivos(atuais => atuais.filter((_, i) => i !== indice))
                      }
                    >
                      <X size={15} aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="entrega-anexos">
            <h3>Links</h3>

            {links.map((link, indice) => (
              <div className="entrega-link" key={indice}>
                <input
                  placeholder="Nome (ex.: Repositório no GitHub)"
                  aria-label={`Nome do link ${indice + 1}`}
                  value={link.nome}
                  onChange={evento => alterarLink(indice, 'nome', evento.target.value)}
                />
                <input
                  type="url"
                  placeholder="https://…"
                  aria-label={`Endereço do link ${indice + 1}`}
                  value={link.endereco}
                  onChange={evento =>
                    alterarLink(indice, 'endereco', evento.target.value)
                  }
                  required
                />
                <button
                  type="button"
                  aria-label={`Remover link ${indice + 1}`}
                  onClick={() =>
                    setLinks(atuais => atuais.filter((_, i) => i !== indice))
                  }
                >
                  <X size={15} aria-hidden="true" />
                </button>
              </div>
            ))}

            <button
              className="gestao-botao entrega-botao"
              type="button"
              onClick={() => setLinks(atuais => [...atuais, { nome: '', endereco: '' }])}
            >
              <Link2 size={16} aria-hidden="true" />
              Adicionar link
            </button>
          </div>

          {aviso && <p className="erro" role="alert">{aviso}</p>}

          <div className="gestao-acoes">
            <button className="primario entrega-botao" type="submit">
              <Send size={16} aria-hidden="true" />
              {ocupado ? 'Enviando…' : 'Enviar para avaliação'}
            </button>
          </div>
        </fieldset>
      </form>
    </section>
  )
}

// ---------------------------------------------------------------------------
// RF09: avaliação da entrega (coordenador, atividade em revisão)
// ---------------------------------------------------------------------------

type DecisaoAvaliacao = 'APROVADA' | 'AJUSTES_SOLICITADOS'

function FormularioAvaliacao({
  entrega,
  ocupado,
  onAvaliar,
}: {
  entrega: Entrega
  ocupado: boolean
  onAvaliar: (decisao: DecisaoAvaliacao, parecer: string) => Promise<boolean>
}) {
  const [decisao, setDecisao] = useState<DecisaoAvaliacao | ''>('')
  const [parecer, setParecer] = useState('')
  const [aviso, setAviso] = useState('')

  async function avaliar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    if (!decisao) {
      setAviso('Escolha aprovar ou solicitar ajustes.')
      return
    }

    // RN07: pedir ajustes exige parecer.
    if (decisao === 'AJUSTES_SOLICITADOS' && !parecer.trim()) {
      setAviso('Explique no parecer o que precisa ser ajustado.')
      return
    }

    const confirmacao = decisao === 'APROVADA'
      ? 'Aprovar esta entrega e concluir a atividade?'
      : 'Solicitar ajustes e devolver a atividade ao responsável?'

    if (!window.confirm(confirmacao)) return

    const avaliado = await onAvaliar(decisao, parecer.trim())

    if (avaliado) {
      setDecisao('')
      setParecer('')
    }
  }

  return (
    <section className="cartao" aria-labelledby="titulo-avaliar-entrega">
      <h2 id="titulo-avaliar-entrega">Avaliar entrega</h2>

      <p className="avaliacao-entrega-resumo">
        Entrega de <strong>{entrega.enviada_por}</strong> em{' '}
        {formatoDataHora.format(new Date(entrega.data_hora_envio))}. Confira a
        descrição, os arquivos e os links na seção “Entregas” e compare com o
        critério de aceitação.
      </p>

      <form onSubmit={avaliar}>
        <fieldset disabled={ocupado}>
          <fieldset className="avaliacao-opcoes">
            <legend className="campo">Decisão</legend>

            <label>
              <input
                type="radio"
                name="decisao"
                value="APROVADA"
                checked={decisao === 'APROVADA'}
                onChange={() => {
                  setDecisao('APROVADA')
                  setAviso('')
                }}
              />
              <CheckCircle2 size={17} aria-hidden="true" />
              Aprovar
            </label>

            <label>
              <input
                type="radio"
                name="decisao"
                value="AJUSTES_SOLICITADOS"
                checked={decisao === 'AJUSTES_SOLICITADOS'}
                onChange={() => {
                  setDecisao('AJUSTES_SOLICITADOS')
                  setAviso('')
                }}
              />
              <RotateCcw size={17} aria-hidden="true" />
              Solicitar ajustes
            </label>
          </fieldset>

          <label className="campo">
            Parecer
            {decisao === 'AJUSTES_SOLICITADOS'
              ? ' (obrigatório: explique o que deve ser corrigido)'
              : ' (opcional)'}
            <textarea
              rows={4}
              value={parecer}
              onChange={evento => {
                setParecer(evento.target.value)
                setAviso('')
              }}
              required={decisao === 'AJUSTES_SOLICITADOS'}
            />
          </label>

          {aviso && <p className="erro" role="alert">{aviso}</p>}

          <div className="gestao-acoes">
            <button className="primario entrega-botao" type="submit">
              <Send size={16} aria-hidden="true" />
              {ocupado ? 'Registrando…' : 'Registrar avaliação'}
            </button>
          </div>
        </fieldset>
      </form>
    </section>
  )
}

// ---------------------------------------------------------------------------
// Entregas da atividade (base para o RF09)
// ---------------------------------------------------------------------------

function ListaEntregas({ entregas }: { entregas: Entrega[] }) {
  return (
    <section className="cartao" aria-labelledby="titulo-entregas">
      <h2 id="titulo-entregas">Entregas</h2>

      {entregas.length === 0 && (
        <p className="home-muted">Nenhuma entrega enviada para esta atividade.</p>
      )}

      <ul className="entrega-historico">
        {entregas.map(entrega => (
          <li key={entrega.id}>
            <div className="entrega-cabecalho">
              <strong>{entrega.enviada_por}</strong>
              <span>{formatoDataHora.format(new Date(entrega.data_hora_envio))}</span>
              <span className="atividade-situacao">
                {entrega.avaliacao ? entrega.avaliacao.decisao_display : 'Em análise'}
              </span>
            </div>

            <p className="atividade-texto">{entrega.descricao}</p>

            <ul className="entrega-itens">
              {entrega.itens.map(item => (
                <li key={item.id}>
                  {item.tipo === 'ARQUIVO'
                    ? <Paperclip size={15} aria-hidden="true" />
                    : <Link2 size={15} aria-hidden="true" />}
                  <a href={item.url} target="_blank" rel="noreferrer">{item.nome}</a>
                </li>
              ))}
            </ul>

            {entrega.avaliacao && (
              <div className="entrega-avaliacao">
                <strong>
                  {entrega.avaliacao.decisao_display} por {entrega.avaliacao.avaliador}
                </strong>
                {entrega.avaliacao.parecer && (
                  <p className="atividade-texto">{entrega.avaliacao.parecer}</p>
                )}
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}

// ---------------------------------------------------------------------------
// Página
// ---------------------------------------------------------------------------

function ConteudoAtividade({
  projetoId,
  atividadeId,
}: {
  projetoId: string
  atividadeId: number
}) {
  const [atividade, setAtividade] = useState<Atividade | null>(null)
  const [entregas, setEntregas] = useState<Entrega[] | null>(null)
  const [versao, setVersao] = useState(0)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [ocupado, setOcupado] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    Promise.all([
      obterAtividade(projetoId, atividadeId, controller.signal),
      listarEntregas(atividadeId, controller.signal),
    ])
      .then(([dadosAtividade, dadosEntregas]) => {
        if (!controller.signal.aborted) {
          setAtividade(dadosAtividade)
          setEntregas(dadosEntregas)
        }
      })
      .catch(falha => {
        if (!controller.signal.aborted) setErro(mensagemErroProjeto(falha))
      })

    return () => controller.abort()
  }, [projetoId, atividadeId, versao])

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

  // RF08: o responsável envia a entrega.
  async function enviarEntrega(
    descricao: string,
    arquivos: File[],
    links: LinkEntrega[],
  ) {
    setOcupado(true)
    setErro('')
    setSucesso('')

    try {
      await submeterEntrega(atividadeId, descricao, arquivos, links)
      setSucesso('Entrega enviada para avaliação do coordenador.')
      setVersao(atual => atual + 1)
      return true
    } catch (falha) {
      setErro(mensagemErroEntrega(falha))
      return false
    } finally {
      setOcupado(false)
    }
  }

  // RF09: o coordenador avalia a entrega mais recente.
  async function registrarAvaliacao(entregaId: number, decisao: DecisaoAvaliacao, parecer: string) {
    setOcupado(true)
    setErro('')
    setSucesso('')

    try {
      await avaliarEntrega(entregaId, decisao, parecer)
      setSucesso(
        decisao === 'APROVADA'
          ? 'Entrega aprovada. A atividade foi concluída.'
          : 'Ajustes solicitados. A atividade voltou para o responsável.',
      )
      setVersao(atual => atual + 1)
      return true
    } catch (falha) {
      setErro(mensagemErroEntrega(falha))
      return false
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
  const podeEntregar = atividade.sou_responsavel && atividade.status === 'EM_ANDAMENTO'
  const aguardandoAvaliacao =
    atividade.sou_responsavel && atividade.status === 'EM_REVISAO'

  // A lista vem da mais recente para a mais antiga.
  const entregaParaAvaliar =
    atividade.sou_coordenador &&
    atividade.status === 'EM_REVISAO' &&
    entregas?.[0] &&
    !entregas[0].avaliacao
      ? entregas[0]
      : null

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

        {aguardandoAvaliacao && (
          <p className="home-muted">
            Sua entrega foi enviada e aguarda a avaliação do coordenador.
          </p>
        )}
      </section>

      {podeEntregar && (
        <FormularioEntrega ocupado={ocupado} onEnviar={enviarEntrega} />
      )}

      {entregaParaAvaliar && (
        <FormularioAvaliacao
          key={entregaParaAvaliar.id}
          entrega={entregaParaAvaliar}
          ocupado={ocupado}
          onAvaliar={(decisao, parecer) =>
            registrarAvaliacao(entregaParaAvaliar.id, decisao, parecer)
          }
        />
      )}

      {entregas && <ListaEntregas entregas={entregas} />}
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
