import { useEffect, useState } from 'react'
import api from './services/api'

function App() {
  const [mensagem, setMensagem] = useState('Conectando...')
  const [conectado, setConectado] = useState(false)

  useEffect(() => {
    api.get('health/')
      .then(response => {
        setMensagem(response.data.message)
        setConectado(true)
      })
      .catch(() => {
        setMensagem('Erro ao conectar com o back-end.')
      })
  }, [])

  return (
    <main className="min-h-screen bg-slate-100 flex
                     items-center justify-center p-6">

      <div className="bg-white rounded-xl shadow-lg
                      p-10 max-w-xl text-center">

        <h1 className="text-3xl font-bold text-slate-800">
          ResearchHub
        </h1>

        <p className="mt-3 text-slate-500">
          Sistema de Gerenciamento de Projetos de Pesquisa
        </p>

        <div className={`mt-6 p-4 rounded-lg ${
          conectado
            ? 'bg-green-100 text-green-700'
            : 'bg-slate-100 text-slate-700'
        }`}>
          {mensagem}
        </div>

        <p className="mt-6 text-sm text-slate-400">
          React + Django + PostgreSQL
        </p>

      </div>
    </main>
  )
}

export default App