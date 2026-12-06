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

export interface Atividade extends Omit<DadosAtividade, 'responsaveis_ids'> {
  id: number
  status_display: string
  responsaveis: { id: number; nome: string; ativo: boolean }[]
}