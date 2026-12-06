export interface DadosNovoProjeto {
  titulo: string
  resumo: string
  objetivos: string
  data_inicio: string
  data_prevista_termino: string
}

export type PapelEquipe = 'COORDENADOR' | 'MEMBRO'

export interface ProjetoCriado extends DadosNovoProjeto {
  id: number
  status: 'ATIVO' | 'ENCERRADO'
  percentual_progresso: number
  meu_papel: PapelEquipe | null
}

// Formato que vem de /api/projetos/<id>/membros/
export interface MembroApi {
  id: number
  usuario: { id: number; nome: string; email: string }
  papel: PapelEquipe
  ativo: boolean
}

export interface MembroProjeto {
  id: number
  usuario_id: number
  nome: string
  email: string
  papel: PapelEquipe
}
