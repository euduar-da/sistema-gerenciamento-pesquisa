import { useEffect, useState, type FormEvent } from 'react'
import {
  ArrowLeft, Building2, GraduationCap, IdCard, Link2, LogOut, Mail, UserRound,
} from 'lucide-react'
import { Link, Navigate } from 'react-router-dom'

import { Campo } from '../components/Campo'
import { useAuth } from '../hooks/useAuth'
import { mensagemDeErro, obterPerfil, salvarPerfil } from '../services/auth'
import type { PerfilUsuario } from '../types/auth'
function formatarCpf(valor: string) {
  return valor
    .replace(/\D/g, '')
    .slice(0, 11)
    .replace(/^(\d{3})(\d)/, '$1.$2')
    .replace(/^(\d{3}\.\d{3})(\d)/, '$1.$2')
    .replace(/^(\d{3}\.\d{3}\.\d{3})(\d)/, '$1-$2')
}
function PerfilConta() {
  const { sair, atualizarUsuario } = useAuth()
  const [perfil, setPerfil] = useState<PerfilUsuario | null>(null)
  const [editando, setEditando] = useState(false)
  const [cpfFormatado, setCpfFormatado] = useState('')
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [ocupado, setOcupado] = useState<'salvando' | 'saindo' | null>(null)
  const [tentativa, setTentativa] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    obterPerfil(controller.signal)
      .then(dados => {
        if (!controller.signal.aborted) setPerfil(dados)
      })
      .catch(erro => {
        if (!controller.signal.aborted) setErro(mensagemDeErro(erro))
      })

    return () => controller.abort()
  }, [tentativa])

  function abrirEdicao(atual: PerfilUsuario) {
    setCpfFormatado(formatarCpf(atual.cpf))
    setErro('')
    setSucesso('')
    setEditando(true)
  }

  async function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const campos = new FormData(evento.currentTarget)
    const cpf = cpfFormatado.replace(/\D/g, '')

    if (cpf.length !== 11) {
      setErro('Informe o CPF com 11 dígitos.')
      return
    }

    setOcupado('salvando')
    setErro('')

    try {
      const atualizado = await salvarPerfil({
        nome: String(campos.get('nome') ?? '').trim(),
        cpf,
        link_lattes: String(campos.get('link_lattes') ?? '').trim(),
        titulacao: String(campos.get('titulacao') ?? '').trim(),
        instituicao_origem: String(campos.get('instituicao_origem') ?? '').trim(),
      })

      setPerfil(atualizado)
      atualizarUsuario(atualizado)
      setEditando(false)
      setSucesso('Perfil atualizado com sucesso.')
    } catch (erro) {
      setErro(mensagemDeErro(erro))
    } finally {
      setOcupado(null)
    }
  }

  async function encerrar() {
    setOcupado('saindo')
    setErro('')
    setSucesso('')

    try {
      await sair()
    } catch (erro) {
      setErro(mensagemDeErro(erro))
    } finally {
      setOcupado(null)
    }
  }

  return (
    <>
      <Link className="voltar" to="/home">
        <ArrowLeft size={16} aria-hidden="true" /> Voltar para a Home
      </Link>
      <h1>Meu perfil</h1>

      {erro && <p role="alert" className="erro">{erro}</p>}
      {sucesso && <p role="status" className="sucesso">{sucesso}</p>}

      {!perfil && (erro ? (
        <button
          className="primario"
          type="button"
          onClick={() => {
            setErro('')
            setTentativa(anterior => anterior + 1)
          }}
        >
          Tentar novamente
        </button>
      ) : <p role="status">Carregando perfil…</p>)}

      {perfil && (editando ? (
        <form onSubmit={salvar} aria-busy={ocupado === 'salvando'}>
          <fieldset
            className="grid min-w-0 gap-4 border-0 p-0"
            disabled={ocupado !== null}
          >
            <Campo
              rotulo="Nome" icone={UserRound} name="nome"
              defaultValue={perfil.nome} maxLength={150} required
            />
            <Campo
              rotulo="E-mail" icone={Mail} type="email"
              value={perfil.email} readOnly
            />
            <Campo
              rotulo="CPF" icone={IdCard} name="cpf" inputMode="numeric"
              value={cpfFormatado}
              onChange={evento => setCpfFormatado(formatarCpf(evento.target.value))}
              required
            />
            <Campo
              rotulo="Link do currículo Lattes" icone={Link2} name="link_lattes"
              type="url" defaultValue={perfil.link_lattes} maxLength={200} required
            />
            <Campo
              rotulo="Titulação (opcional)" icone={GraduationCap} name="titulacao"
              defaultValue={perfil.titulacao} maxLength={100}
            />
            <Campo
              rotulo="Instituição de origem (opcional)" icone={Building2}
              name="instituicao_origem" defaultValue={perfil.instituicao_origem}
              maxLength={200}
            />

            <button className="primario" type="submit">
              {ocupado === 'salvando' ? 'Salvando…' : 'Salvar alterações'}
            </button>
            <button
              className="voltar"
              type="button"
              onClick={() => {
                setErro('')
                setEditando(false)
              }}
            >
              Cancelar
            </button>
          </fieldset>
        </form>
      ) : (
        <>
          <dl className="perfil">
            <dt>Nome</dt><dd>{perfil.nome}</dd>
            <dt>E-mail</dt><dd>{perfil.email}</dd>
            <dt>CPF</dt><dd>{formatarCpf(perfil.cpf)}</dd>
            <dt>Currículo Lattes</dt>
            <dd><a href={perfil.link_lattes}>{perfil.link_lattes}</a></dd>
            <dt>Titulação</dt><dd>{perfil.titulacao || 'Não informada'}</dd>
            <dt>Instituição de origem</dt>
            <dd>{perfil.instituicao_origem || 'Não informada'}</dd>
          </dl>

          <button
            className="primario"
            type="button"
            onClick={() => abrirEdicao(perfil)}
            disabled={ocupado !== null}
          >
            Editar perfil
          </button>
        </>
      ))}

      <button
        className="voltar"
        type="button"
        onClick={encerrar}
        disabled={ocupado !== null}
      >
        <LogOut size={18} aria-hidden="true" />
        {ocupado === 'saindo' ? 'Saindo…' : 'Sair da conta'}
      </button>
    </>
  )
}

export function MinhaConta() {
  const { usuario, verificando, falhaDeConexao } = useAuth()

  if (verificando) return <p role="status">Consultando sua sessão…</p>

  if (falhaDeConexao) return (
    <>
      <h1>Conexão indisponível</h1>
      <p className="subtitulo">Não foi possível verificar sua sessão.</p>
      <button
        className="primario"
        type="button"
        onClick={() => window.location.reload()}
      >
        Tentar novamente
      </button>
    </>
  )

  if (!usuario) return <Navigate to="/entrar" replace />

  return <PerfilConta key={usuario.id} />
}