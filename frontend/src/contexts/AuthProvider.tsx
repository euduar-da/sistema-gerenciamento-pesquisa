import { useEffect, useState, type ReactNode } from 'react'
import { AuthContext } from './AuthContext'
import * as auth from '../services/auth'
import type { Usuario } from '../types/auth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [verificando, setVerificando] = useState(true)
  const [falhaDeConexao, setFalhaDeConexao] = useState(false)

  useEffect(() => {
    let ativo = true
    auth.obterSessao()
      .then(atual => { if (ativo) setUsuario(atual) })
      .catch(() => { if (ativo) setFalhaDeConexao(true) })
      .finally(() => { if (ativo) setVerificando(false) })
    return () => { ativo = false }
  }, [])

  async function entrar(email: string, senha: string) {
    setUsuario(await auth.entrar(email, senha))
    setFalhaDeConexao(false)
  }

  async function sair() {
    await auth.sair()
    setUsuario(null)
  }

  return (
    <AuthContext.Provider value={{ usuario, verificando, falhaDeConexao, entrar, sair }}>
      {children}
    </AuthContext.Provider>
  )
}
