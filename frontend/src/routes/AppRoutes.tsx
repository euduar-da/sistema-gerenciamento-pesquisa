import { useEffect } from 'react'
import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { LayoutAcesso } from '../components/LayoutAcesso'
import { useAuth } from '../hooks/useAuth'
import { Login } from '../pages/Login'
import { Cadastro } from '../pages/Cadastro'
import { MinhaConta } from '../pages/MinhaConta'
import { NovoProjeto } from '../pages/projetos/NovoProjeto'
import { Home } from '../pages/dashboard/Home'
import { EditarProjeto } from '../pages/projetos/EditarProjeto'
import { DetalheAtividade } from '../pages/atividades/DetalheAtividade'

function AcessoPublico() {
  const { usuario } = useAuth()
  return usuario ? <Navigate to="/home" replace /> : <Outlet />
}

export function AppRoutes() {
  const { pathname } = useLocation()
  useEffect(() => {
    const titulo = pathname === '/conta' ? 'Minha conta' : pathname === '/cadastro' ? 'Criar conta' : 'Entrar'
    document.title = titulo + ' | Projeto em Curso'
    window.scrollTo(0, 0)
  }, [pathname])
  return (
    <Routes>
      <Route path="/home" element={<Home />} />
      <Route path="/projetos/novo" element={<NovoProjeto />} />
      <Route path="/projetos/:id/editar" element={<EditarProjeto />} />
      <Route
        path="/projetos/:projetoId/atividades/:atividadeId"
        element={<DetalheAtividade />}
      />
      <Route element={<LayoutAcesso />}>
        <Route element={<AcessoPublico />}>
          <Route path="entrar" element={<Login />} />
          <Route path="cadastro" element={<Cadastro />} />
        </Route>
        <Route path="conta" element={<MinhaConta />} />
        <Route path="*" element={<Navigate to="/entrar" replace />} />
      </Route>
    </Routes>
  )
}
