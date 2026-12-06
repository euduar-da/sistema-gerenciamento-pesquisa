import type { StatusAtividade } from './dashboard'

export const prioridadesAtividade = {
  BAIXA: 'Baixa',
  MEDIA: 'Média',
  ALTA: 'Alta',
} as const

export type PrioridadeAtividade = keyof typeof prioridadesAtividade

export interface DadosAtividade {
  titulo: string
  descricao: string
  prazo: string
  prioridade: PrioridadeAtividade
  criterio_aceitacao: string
  responsaveis_ids: number[]
}

export interface ResponsavelAtividade {
  id: number
  nome: string
  email?: string
  papel?: string
  ativo: boolean
}

export interface Atividade extends Omit<DadosAtividade, 'responsaveis_ids'> {
  id: number
  status: StatusAtividade
  status_display: string
  prioridade_display: string
  atrasada: boolean
  sou_coordenador: boolean
  sou_responsavel: boolean
  responsaveis: ResponsavelAtividade[]
}
