import { isAxiosError } from 'axios'
import api from './api'
import { mensagemErroProjeto } from './projetos'
import type { Entrega, LinkEntrega } from '../types/entrega'

export async function listarEntregas(atividadeId: number, signal: AbortSignal) {
  const { data } = await api.get<Entrega[]>('entregas/', {
    params: { atividade: atividadeId },
    signal,
  })
  return data
}

// RF08: envia descrição, arquivos (upload) e links em multipart/form-data.
export async function submeterEntrega(
  atividadeId: number,
  descricao: string,
  arquivos: File[],
  links: LinkEntrega[],
) {
  const dados = new FormData()
  dados.append('atividade', String(atividadeId))
  dados.append('descricao', descricao)
  arquivos.forEach(arquivo => dados.append('arquivos', arquivo))
  dados.append('links', JSON.stringify(links))

  const { data } = await api.post<Entrega>('entregas/', dados)
  return data
}

// As rotas de entregas respondem erros como {"mensagem": "..."}.
export function mensagemErroEntrega(erro: unknown): string {
  if (isAxiosError(erro)) {
    const mensagem = (erro.response?.data as { mensagem?: unknown } | undefined)
      ?.mensagem

    if (typeof mensagem === 'string' && mensagem) return mensagem
  }

  return mensagemErroProjeto(erro)
}

// RF09: o coordenador aprova ou solicita ajustes (parecer obrigatório nos ajustes).
export async function avaliarEntrega(
  entregaId: number,
  decisao: 'APROVADA' | 'AJUSTES_SOLICITADOS',
  parecer: string,
) {
  const { data } = await api.post<Entrega>(`entregas/${entregaId}/avaliar/`, {
    decisao,
    parecer,
  })
  return data
}
