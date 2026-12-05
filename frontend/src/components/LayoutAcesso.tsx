import { ClipboardList, FolderOpen, UsersRound } from 'lucide-react'
import { Outlet } from 'react-router-dom'
import marca from '../assets/marca.svg'

export function LayoutAcesso() {
  return (
    <div className="acesso">
      <aside className="institucional" aria-label="Sobre o Pesquisa em Curso">
        <div className="apresentacao">
          <div className="marca"><img src={marca} alt="" width="49" height="49" /><span>Pesquisa<strong>EmCurso</strong></span></div>
          <div className="chamada">
            <span className="traco" aria-hidden="true" />
            <h2>Gestão de projetos <br />de pesquisa</h2>
            <p>Um espaço para organizar projetos, acompanhar atividades e trabalhar com sua equipe.</p>
          </div>
          <dl className="recursos">
            <div><dt><FolderOpen />Projetos</dt><dd>Planejamento e objetivos</dd></div>
            <div><dt><UsersRound />Equipes</dt><dd>Participantes e responsáveis</dd></div>
            <div><dt><ClipboardList />Atividades</dt><dd>Prazos, entregas e revisão</dd></div>
          </dl>
        </div>
      </aside>
      <main className="area-formulario">
        <div className="grupo-cartao">
          <div className="cartao"><Outlet /></div>
          <footer>Pesquisa em Curso <span aria-hidden="true">·</span> Gestão de pesquisa</footer>
        </div>
      </main>
    </div>
  )
}
