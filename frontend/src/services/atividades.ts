import api from './api'
import type { Atividade, DadosAtividade } from '../types/atividade'

function caminhoAtividades(projetoId: string) {
  return `projetos/${projetoId}/atividades/`
}

// RF10: filtros aceitos pela API (vazios são ignorados).
export interface FiltrosAtividade {
  status?: string
  prioridade?: string
  responsavel?: string
  prazo_de?: string
  prazo_ate?: string
  atrasada?: boolean
}

export async function listarAtividades(
  projetoId: string,
  signal: AbortSignal,
  filtros: FiltrosAtividade = {},
) {
  const params = Object.fromEntries(
    Object.entries(filtros).filter(
      ([, valor]) => valor !== undefined && valor !== '' && valor !== false,
    ),
  )

  const { data } = await api.get<Atividade[]>(caminhoAtividades(projetoId), {
    params,
    signal,
  })
  return data
}

export async function obterAtividade(
  projetoId: string,
  atividadeId: number,
  signal: AbortSignal,
) {
  const { data } = await api.get<Atividade>(
    `${caminhoAtividades(projetoId)}${atividadeId}/`,
    { signal },
  )
  return data
}

export async function criarAtividade(projetoId: string, dados: DadosAtividade) {
  const { data } = await api.post<Atividade>(caminhoAtividades(projetoId), dados)
  return data
}

export async function editarAtividade(
  projetoId: string,
  atividadeId: number,
  dados: DadosAtividade,
) {
  const { data } = await api.patch<Atividade>(
    `${caminhoAtividades(projetoId)}${atividadeId}/`,
    dados,
  )
  return data
}

export async function excluirAtividade(projetoId: string, atividadeId: number) {
  await api.delete(`${caminhoAtividades(projetoId)}${atividadeId}/`)
}

// RF07: o responsável inicia a atividade (Pendente → Em andamento).
export async function atualizarStatusAtividade(
  projetoId: string,
  atividadeId: number,
  status: 'EM_ANDAMENTO',
) {
  const { data } = await api.patch<Atividade>(
    `${caminhoAtividades(projetoId)}${atividadeId}/status/`,
    { status },
  )
  return data
}
