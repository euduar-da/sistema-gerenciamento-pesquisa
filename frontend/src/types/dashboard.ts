export interface ProjetoHome {
  id: number
  titulo: string
  resumo: string
  status: string
  papel: string
  pode_gerenciar: boolean
}

export const rotulosAtividade = {
  PENDENTE: 'Pendente',
  EM_ANDAMENTO: 'Em andamento',
  EM_REVISAO: 'Em revisão',
  CONCLUIDA: 'Concluída',
} as const

export type StatusAtividade = keyof typeof rotulosAtividade

export interface LinhaAtividade {
  id: number
  titulo: string
  prazo: string
  status: StatusAtividade
}

export interface PainelDados {
  percentual_progresso: number
  atividades_por_status: Record<StatusAtividade, number>
  atividades_atrasadas: LinhaAtividade[]
  minhas_pendencias: LinhaAtividade[]
  historico_entregas: {
    id: number
    atividade: string
    enviada_por: string
    data_hora_envio: string
    decisao: string | null
    parecer: string | null
    itens: { id: number; nome: string; url: string }[]
  }[]
}