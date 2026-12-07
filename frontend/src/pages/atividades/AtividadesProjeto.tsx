import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ClipboardList, Plus } from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  criarAtividade,
  editarAtividade,
  excluirAtividade,
  listarAtividades,
} from '../../services/atividades'
import { mensagemErroProjeto } from '../../services/projetos'
import {
  prioridadesAtividade,
  type Atividade,
  type DadosAtividade,
} from '../../types/atividade'
import type { MembroProjeto } from '../../types/projeto'

import './AtividadesProjeto.css'

interface AtividadesProjetoProps {
  projetoId: string
  equipe: MembroProjeto[]
  dataInicio: string
  dataTermino: string
  bloqueado: boolean
}

interface FormularioAtividadeProps {
  atividade?: Atividade
  equipe: MembroProjeto[]
  dataInicio: string
  dataTermino: string
  ocupado: boolean
  onSalvar: (dados: DadosAtividade) => void
  onCancelar: () => void
}

const formatoPrazo = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC' })

function FormularioAtividade({
  atividade,
  equipe,
  dataInicio,
  dataTermino,
  ocupado,
  onSalvar,
  onCancelar,
}: FormularioAtividadeProps) {
  const tituloRef = useRef<HTMLInputElement>(null)
  const [erroResponsaveis, setErroResponsaveis] = useState(false)
  const responsaveisAtuais = new Set(
    atividade?.responsaveis.map(membro => membro.id),
  )

  useEffect(() => {
    tituloRef.current?.focus()
  }, [])

  function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    const formulario = new FormData(evento.currentTarget)
    const responsaveis = formulario.getAll('responsaveis').map(Number)
    const prioridade = formulario.get('prioridade')

    if (responsaveis.length === 0) {
      setErroResponsaveis(true)
      evento.currentTarget
        .querySelector<HTMLInputElement>('input[name="responsaveis"]')
        ?.focus()
      return
    }

    if (prioridade !== 'BAIXA' && prioridade !== 'MEDIA' && prioridade !== 'ALTA') {
      return
    }

    onSalvar({
      titulo: String(formulario.get('titulo')).trim(),
      descricao: String(formulario.get('descricao')).trim(),
      prazo: String(formulario.get('prazo')),
      prioridade,
      criterio_aceitacao: String(formulario.get('criterio_aceitacao')).trim(),
      responsaveis_ids: responsaveis,
    })
  }

  return (
    <form className="atividade-formulario" onSubmit={salvar}>
      <h3>{atividade ? 'Editar atividade' : 'Nova atividade'}</h3>

      <fieldset disabled={ocupado}>
        <label className="campo">
          Título da atividade
          <input
            ref={tituloRef}
            name="titulo"
            maxLength={255}
            defaultValue={atividade?.titulo}
            required
          />
        </label>

        <label className="campo">
          Descrição
          <textarea
            name="descricao"
            rows={3}
            defaultValue={atividade?.descricao}
            required
          />
        </label>

        <div className="novo-projeto-datas">
          <label className="campo">
            Prazo
            <input
              name="prazo"
              type="date"
              min={dataInicio}
              max={dataTermino}
              defaultValue={atividade?.prazo}
              required
            />
          </label>

          <div className="campo">
            <label htmlFor="atividade-prioridade">Prioridade</label>
            <select
              id="atividade-prioridade"
              name="prioridade"
              defaultValue={atividade?.prioridade ?? ''}
              required
            >
              <option value="" disabled>Selecione a prioridade</option>

              {Object.entries(prioridadesAtividade).map(([valor, rotulo]) => (
                <option key={valor} value={valor}>{rotulo}</option>
              ))}
            </select>
          </div>
        </div>

        <label className="campo">
          Critério de aceitação
          <textarea
            name="criterio_aceitacao"
            rows={3}
            defaultValue={atividade?.criterio_aceitacao}
            required
          />
        </label>

        <fieldset
          className="atividade-responsaveis"
          aria-describedby={
            erroResponsaveis ? 'atividade-erro-responsaveis' : undefined
          }
        >
          <legend>Responsáveis pela atividade</legend>

          {equipe.map(membro => (
            <label key={membro.id}>
              <input
                name="responsaveis"
                type="checkbox"
                value={membro.id}
                defaultChecked={responsaveisAtuais.has(membro.id)}
                onChange={() => setErroResponsaveis(false)}
              />
              {membro.nome} ({membro.email})
            </label>
          ))}

          {erroResponsaveis && (
            <p className="erro" id="atividade-erro-responsaveis" role="alert">
              Selecione pelo menos um responsável da equipe.
            </p>
          )}
        </fieldset>

        <div className="gestao-acoes">
          <button className="primario" type="submit">
            {atividade ? 'Salvar atividade' : 'Cadastrar atividade'}
          </button>

          <button className="gestao-botao" type="button" onClick={onCancelar}>
            Cancelar
          </button>
        </div>
      </fieldset>
    </form>
  )
}

export function AtividadesProjeto({
  projetoId,
  equipe,
  dataInicio,
  dataTermino,
  bloqueado,
}: AtividadesProjetoProps) {
  const [atividades, setAtividades] = useState<Atividade[] | null>(null)
  const [formulario, setFormulario] = useState<Atividade | 'novo' | null>(null)
  const [tentativa, setTentativa] = useState(0)
  const [ocupado, setOcupado] = useState(false)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const acoesBloqueadas = bloqueado || ocupado

  useEffect(() => {
    const controller = new AbortController()

    listarAtividades(projetoId, controller.signal)
      .then(lista => {
        if (!controller.signal.aborted) setAtividades(lista)
      })
      .catch(erro => {
        if (!controller.signal.aborted) setErro(mensagemErroProjeto(erro))
      })

    return () => controller.abort()
  }, [projetoId, tentativa])

  function abrirFormulario(atividade: Atividade | 'novo' | null) {
    setErro('')
    setSucesso('')
    setFormulario(atividade)
  }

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

  function salvar(dados: DadosAtividade) {
    if (!formulario) return

    void executar(async () => {
      const atividade = formulario === 'novo'
        ? await criarAtividade(projetoId, dados)
        : await editarAtividade(projetoId, formulario.id, dados)

      setAtividades(atuais => [
        ...(atuais ?? []).filter(item => item.id !== atividade.id),
        atividade,
      ].sort((a, b) => a.prazo.localeCompare(b.prazo) || a.id - b.id))

      setFormulario(null)
      setSucesso(formulario === 'novo' ? 'Atividade cadastrada.' : 'Atividade atualizada.')
    })
  }

  function excluir(atividade: Atividade) {
    if (!window.confirm(`Excluir a atividade “${atividade.titulo}”?`)) return

    void executar(async () => {
      await excluirAtividade(projetoId, atividade.id)
      setAtividades(atuais => atuais?.filter(item => item.id !== atividade.id) ?? [])

      if (formulario && formulario !== 'novo' && formulario.id === atividade.id) {
        setFormulario(null)
      }

      setSucesso('Atividade excluída.')
    })
  }

  return (
    <section
      className="cartao atividades-projeto"
      aria-labelledby="titulo-atividades"
      aria-busy={ocupado}
    >
      <div className="atividades-cabecalho">
        <h2 id="titulo-atividades">Atividades do projeto</h2>

       <button
        type="button"
        className="gestao-botao atividade-nova"
        disabled={acoesBloqueadas || !atividades || equipe.length === 0}
        onClick={() => abrirFormulario('novo')}
        >
        <Plus size={18} aria-hidden="true" />
        Nova atividade
        </button>
      </div>

      {erro && <p className="erro" role="alert">{erro}</p>}
      {sucesso && <p className="sucesso" role="status">{sucesso}</p>}

      {atividades === null && (erro ? (
        <button
          className="gestao-botao"
          type="button"
          onClick={() => {
            setErro('')
            setTentativa(atual => atual + 1)
          }}
        >
          Tentar novamente
        </button>
      ) : <p role="status">Carregando atividades…</p>)}

        {atividades?.length === 0 && !formulario && (
        <div className="atividades-vazio">
            <span className="atividades-vazio-icone">
            <ClipboardList size={22} aria-hidden="true" />
            </span>
            <p>Nenhuma atividade cadastrada.</p>
        </div>
        )}
      {atividades && equipe.length === 0 && (
        <p>Adicione um participante à equipe para atribuir atividades.</p>
      )}

      {formulario && (
        <FormularioAtividade
          key={formulario === 'novo' ? 'novo' : formulario.id}
          atividade={formulario === 'novo' ? undefined : formulario}
          equipe={equipe}
          dataInicio={dataInicio}
          dataTermino={dataTermino}
          ocupado={acoesBloqueadas}
          onSalvar={salvar}
          onCancelar={() => abrirFormulario(null)}
        />
      )}

      {!!atividades?.length && (
        <ul className="gestao-membros">
          {atividades.map(atividade => (
            <li key={atividade.id}>
              <div className="gestao-identidade">
                <strong>
                  <Link to={`/projetos/${projetoId}/atividades/${atividade.id}`}>
                    {atividade.titulo}
                  </Link>
                </strong>
                <span>Prazo: {formatoPrazo.format(new Date(atividade.prazo))}</span>
                <span>
                  Prioridade {prioridadesAtividade[atividade.prioridade]} · {atividade.status_display}
                </span>
                <span>
                  Responsáveis: {atividade.responsaveis
                    .filter(membro => membro.ativo)
                    .map(membro => membro.nome)
                    .join(', ')}
                </span>
              </div>

              <div className="gestao-acoes">
                <button
                  className="gestao-botao"
                  type="button"
                  aria-label={`Editar ${atividade.titulo}`}
                  disabled={acoesBloqueadas}
                  onClick={() => abrirFormulario(atividade)}
                >
                  Editar
                </button>

                <button
                  className="gestao-botao gestao-perigo"
                  type="button"
                  aria-label={`Excluir ${atividade.titulo}`}
                  disabled={acoesBloqueadas}
                  onClick={() => excluir(atividade)}
                >
                  Excluir
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}