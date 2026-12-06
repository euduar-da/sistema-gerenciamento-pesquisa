export interface DadosNovoProjeto {
  titulo: string
  resumo: string
  objetivos: string
  data_inicio: string
  data_prevista_termino: string
}

export interface ProjetoCriado extends DadosNovoProjeto {
  id: number
  status: 'ATIVO' | 'ENCERRADO'
  meu_papel: PapelEquipe | null
}

export type PapelEquipe = 'COORDENADOR' | 'MEMBRO'

export interface MembroProjeto {
  id: number
  usuario_id: number
  nome: string
  email: string
  papel: PapelEquipe
}