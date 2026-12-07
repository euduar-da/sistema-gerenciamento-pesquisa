export interface Usuario {
  id: number
  nome: string
  email: string
}


export interface Cadastro {
  nome: string
  email: string
  cpf: string
  link_lattes: string
  titulacao: string
  instituicao_origem: string
  password1: string
  password2: string
}

export interface Sessao {
  usuario: Usuario | null
}

export interface PerfilUsuario extends Usuario {
  cpf: string
  link_lattes: string
  titulacao: string
  instituicao_origem: string
}

export type DadosPerfil = Omit<PerfilUsuario, 'id' | 'email'>