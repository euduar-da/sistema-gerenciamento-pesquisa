import { createContext } from 'react'
import type { Usuario } from '../types/auth'

export interface Autenticacao {
  usuario: Usuario | null
  verificando: boolean
  falhaDeConexao: boolean
  entrar: (email: string, senha: string) => Promise<void>
  sair: () => Promise<void>
}

export const AuthContext = createContext<Autenticacao | null>(null)
