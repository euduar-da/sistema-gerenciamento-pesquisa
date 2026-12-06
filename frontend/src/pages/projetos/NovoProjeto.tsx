import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'

import { useAuth } from '../../hooks/useAuth'
import { criarProjeto, mensagemErroProjeto } from '../../services/projetos'

import './NovoProjeto.css'

export function NovoProjeto() {
  const { usuario, verificando, falhaDeConexao } = useAuth()
  const navegar = useNavigate()
  const [salvando, setSalvando] = useState(false)
  const [erro, setErro] = useState('')

  if (!verificando && !falhaDeConexao && !usuario) {
    return <Navigate to="/entrar" replace />
  }

  async function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    const dados = new FormData(evento.currentTarget)
    setErro('')
    setSalvando(true)

    try {
      const criado = await criarProjeto({
        titulo: String(dados.get('titulo') ?? '').trim(),
        resumo: String(dados.get('resumo') ?? '').trim(),
        objetivos: String(dados.get('objetivos') ?? '').trim(),
        data_inicio: String(dados.get('data_inicio') ?? ''),
        data_prevista_termino: String(dados.get('data_prevista_termino') ?? ''),
      })

      navegar(`/projetos/${criado.id}/editar`, {
        replace: true,
        state: { criado: true },
      })
    } catch (erro) {
      setErro(mensagemErroProjeto(erro))
    } finally {
      setSalvando(false)
    }
  }

  return (
    <main className="novo-projeto">
      <header className="projeto-cabecalho">
        <Link className="voltar" to="/home">← Página Home</Link>
        <h1>Cadastro de projetos</h1>
    </header>

      <section className="cartao" aria-labelledby="titulo-novo-projeto">
        <h1 id="titulo-novo-projeto">Dados do projeto</h1>

        {verificando && <p role="status">Consultando sua sessão…</p>}

        {falhaDeConexao && (
          <p className="erro" role="alert">
            Não foi possível verificar sua sessão. Atualize a página para tentar novamente.
          </p>
        )}

        {usuario && (
          <>
            <p className="subtitulo">
              Você será responsável pela coordenação do projeto criado.
            </p>

            <form onSubmit={salvar} aria-busy={salvando}>
              <label className="campo">
                Título
                <input name="titulo" maxLength={255} required />
              </label>

              <label className="campo">
                Resumo
                <textarea name="resumo" rows={3} required />
              </label>

              <label className="campo">
                Objetivos
                <textarea name="objetivos" rows={3} required />
              </label>

              <div className="novo-projeto-datas">
                <label className="campo">
                  Data de início
                  <input name="data_inicio" type="date" required />
                </label>

                <label className="campo">
                  Data prevista de término
                  <input name="data_prevista_termino" type="date" required />
                </label>
              </div>

              {erro && <p className="erro" role="alert">{erro}</p>}

              <button className="primario" type="submit" disabled={salvando}>
                {salvando ? 'Criando projeto…' : 'Criar projeto'}
              </button>
            </form>
          </>
        )}
      </section>
    </main>
  )
}