import { isAxiosError } from 'axios'
import api from './api'
import type { DadosNovoProjeto, ProjetoCriado } from '../types/projeto'

export async function criarProjeto(dados: DadosNovoProjeto) {
  const resposta = await api.post<ProjetoCriado>('projetos/', dados)
  return resposta.data
}

export function mensagemErroProjeto(erro: unknown): string {
  if (isAxiosError(erro)) {
    const resposta = erro.response

    if (resposta?.status === 403 || resposta?.status === 401) {
      return 'Atualize a página para verificar sua sessão e tente novamente.'
    }

    if (resposta?.status === 400 && resposta.data && typeof resposta.data === 'object') {
      const mensagens = Object.values(resposta.data)
        .flat()
        .filter((valor): valor is string => typeof valor === 'string')

      if (mensagens.length > 0) return mensagens.join(' ')
    }
  }

  return 'Não foi possível criar o projeto. Confira a conexão e tente novamente.'
}