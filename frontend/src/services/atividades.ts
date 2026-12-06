import api from './api'
import type { Atividade, DadosAtividade } from '../types/atividade'

function caminhoAtividades(projetoId: string) {
  return `projetos/${projetoId}/atividades/`
}

export async function listarAtividades(projetoId: string, signal: AbortSignal) {
  const { data } = await api.get<Atividade[]>(caminhoAtividades(projetoId), {
    signal,
  })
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