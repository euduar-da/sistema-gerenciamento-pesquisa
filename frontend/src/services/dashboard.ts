import api from './api'
import type { PainelDados, ProjetoHome } from '../types/dashboard'

export async function listarProjetosHome(signal: AbortSignal) {
  const { data } = await api.get<ProjetoHome[]>('dashboard/home/', { signal })
  return data
}

export async function obterPainelProjeto(id: number, signal: AbortSignal) {
  const { data } = await api.get<PainelDados>(`dashboard/projetos/${id}/`, { signal })
  return data
}