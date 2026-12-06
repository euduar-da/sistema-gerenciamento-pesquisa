export interface ItemEntrega {
  id: number
  tipo: 'ARQUIVO' | 'LINK'
  nome: string
  url: string
}

export interface AvaliacaoEntrega {
  id: number
  decisao: 'APROVADA' | 'AJUSTES_SOLICITADOS'
  decisao_display: string
  parecer: string
  avaliador: string
  data_hora: string
}

export interface Entrega {
  id: number
  atividade: number
  descricao: string
  data_hora_envio: string
  enviada_por: string
  itens: ItemEntrega[]
  avaliacao: AvaliacaoEntrega | null
}

export interface LinkEntrega {
  nome: string
  endereco: string
}
