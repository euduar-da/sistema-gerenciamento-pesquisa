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
}