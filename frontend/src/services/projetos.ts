import { isAxiosError } from 'axios'
import api from './api'

import type {
  DadosNovoProjeto,
  MembroApi,
  MembroProjeto,
  PapelEquipe,
  ProjetoCriado,
} from '../types/projeto'

// O back devolve o usuário aninhado; a tela usa os campos "achatados".
function paraMembro(membro: MembroApi): MembroProjeto {
  return {
    id: membro.id,
    usuario_id: membro.usuario.id,
    nome: membro.usuario.nome,
    email: membro.usuario.email,
    papel: membro.papel,
  }
}

export async function criarProjeto(dados: DadosNovoProjeto) {
  const { data } = await api.post<ProjetoCriado>('projetos/', dados)
  return data
}

export async function obterProjeto(id: string, signal: AbortSignal) {
  const { data } = await api.get<ProjetoCriado>(`projetos/${id}/`, { signal })
  return data
}

export async function editarProjeto(id: string, dados: FormData) {
  const { data } = await api.patch<ProjetoCriado>(
    `projetos/${id}/`,
    Object.fromEntries(dados),
  )
  return data
}

export async function encerrarProjeto(id: string) {
  const { data } = await api.post<ProjetoCriado>(`projetos/${id}/encerrar/`)
  return data
}

export async function excluirProjeto(id: string) {
  await api.delete(`projetos/${id}/`)
}

export async function listarMembros(id: string, signal: AbortSignal) {
  const { data } = await api.get<MembroApi[]>(`projetos/${id}/membros/`, {
    signal,
  })
  return data.map(paraMembro)
}

export async function adicionarMembro(
  id: string,
  email: string,
  papel: PapelEquipe,
) {
  const { data } = await api.post<MembroApi>(`projetos/${id}/membros/`, {
    email,
    papel,
  })
  return paraMembro(data)
}

export async function alterarPapel(
  id: string,
  membroId: number,
  papel: PapelEquipe,
) {
  const { data } = await api.patch<MembroApi>(
    `projetos/${id}/membros/${membroId}/`,
    { papel },
  )
  return paraMembro(data)
}

export async function removerMembro(id: string, membroId: number) {
  await api.delete(`projetos/${id}/membros/${membroId}/`)
}

export function mensagemErroProjeto(erro: unknown): string {
  if (isAxiosError(erro)) {
    const resposta = erro.response

    // Formato padrão do back: {"mensagem": "..."}
    const mensagem = (resposta?.data as { mensagem?: unknown } | undefined)
      ?.mensagem

    if (resposta?.status === 404) {
      return 'O registro não existe ou sua conta não tem acesso a ele.'
    }

    if (resposta?.status === 403 && typeof mensagem === 'string') {
      return mensagem
    }

    if (resposta?.status === 403 || resposta?.status === 401) {
      return 'Atualize a página para verificar sua sessão e tente novamente.'
    }

    if (
      resposta?.status === 400 &&
      resposta.data &&
      typeof resposta.data === 'object'
    ) {
      const mensagens = Object.values(resposta.data)
        .flat()
        .filter((valor): valor is string => typeof valor === 'string')

      if (mensagens.length > 0) return mensagens.join(' ')
    }
  }

  return 'Não foi possível concluir a operação. Confira a conexão e tente novamente.'
}
