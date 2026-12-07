import axios from 'axios'
import api from './api'
import type { Cadastro, DadosPerfil, PerfilUsuario, Sessao, Usuario} from '../types/auth'
const config = { timeout: 10000 }

export async function obterSessao(): Promise<Usuario | null> {
  const { data } = await api.get<Sessao>('usuarios/sessao/', config)
  return data.usuario
}

// A consulta também fornece um cookie CSRF novo caso o anterior tenha expirado.
async function enviar<T>(rota: string, campos: Record<string, string> = {}) {
  await obterSessao()
  const { data } = await api.post<T>('usuarios/' + rota + '/', new URLSearchParams(campos), config)
  return data
}

export async function entrar(email: string, senha: string) {
  const data = await enviar<{ usuario: Usuario }>('entrar', { email, senha })
  return data.usuario
}

export function cadastrar(dados: Cadastro) {
  return enviar<void>('cadastro', { ...dados })
}

export function sair() {
  return enviar<void>('sair')
}

export async function obterPerfil(signal: AbortSignal) {
  const { data } = await api.get<PerfilUsuario>('usuarios/perfil/', {
    ...config,
    signal,
  })
  return data
}

export async function salvarPerfil(dados: DadosPerfil) {
  await obterSessao()
  const { data } = await api.patch<PerfilUsuario>(
    'usuarios/perfil/',
    dados,
    config,
  )
  return data
}

export function mensagemDeErro(erro: unknown): string {
  if (axios.isAxiosError(erro)) {
    const mensagem = erro.response?.data?.mensagem
    if (typeof mensagem === 'string') return mensagem
    if (erro.response?.status === 403) return 'Atualize a página e tente novamente.'
  }
  return 'Não foi possível acessar o sistema. Confira a conexão e tente novamente.'
}
