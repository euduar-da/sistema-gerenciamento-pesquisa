import { useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Building2, GraduationCap, IdCard, Link2, LockKeyhole, Mail, UserRound } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { Campo } from '../components/Campo'
import { cadastrar, mensagemDeErro } from '../services/auth'

function formatarCpf(valor: string) {
  return valor
    .replace(/\D/g, '')
    .slice(0, 11)
    .replace(/^(\d{3})(\d)/, '$1.$2')
    .replace(/^(\d{3}\.\d{3})(\d)/, '$1.$2')
    .replace(/^(\d{3}\.\d{3}\.\d{3})(\d)/, '$1-$2')
}

export function Cadastro() {
  const navegar = useNavigate()
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [cpfFormatado, setCpfFormatado] = useState('')

  async function enviar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const dados = new FormData(event.currentTarget)
    const password1 = String(dados.get('password1'))
    const password2 = String(dados.get('password2'))
    if (password1 !== password2) {
      setErro('A confirmação precisa ser igual à senha.')
      return
    }
    // O backend guarda o CPF só com os 11 dígitos (RN10).
    const cpf = String(dados.get('cpf')).replace(/\D/g, '')
    if (cpf.length !== 11) {
      setErro('Informe o CPF com 11 dígitos.')
      return
    }
    setErro('')
    setEnviando(true)
    try {
      await cadastrar({
        nome: String(dados.get('nome')).trim(),
        email: String(dados.get('email')).trim(),
        cpf,
        link_lattes: String(dados.get('link_lattes')).trim(),
        titulacao: String(dados.get('titulacao')).trim(),
        instituicao_origem: String(dados.get('instituicao_origem')).trim(),
        password1, password2,
      })
      navegar('/entrar', { replace: true, state: { cadastrado: true } })
    } catch (e) {
      setErro(mensagemDeErro(e))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <Link className="voltar" to="/entrar"><ArrowLeft size={16} />Voltar ao login</Link>
      <h1>Criar conta</h1>
      <p className="subtitulo">Cadastre seus dados para acessar o sistema.</p>
      <form onSubmit={enviar}>
        <Campo rotulo="Nome" icone={UserRound} name="nome" autoComplete="name" maxLength={150} required />
        <Campo rotulo="E-mail" icone={Mail} name="email" type="email" autoComplete="email" required />
        <Campo rotulo="CPF" icone={IdCard} name="cpf" inputMode="numeric" autoComplete="off" placeholder="000.000.000-00" value={cpfFormatado} onChange={evento => setCpfFormatado(formatarCpf(evento.target.value))}required/>        <Campo rotulo="Link do currículo Lattes" icone={Link2} name="link_lattes" type="url" placeholder="https://lattes.cnpq.br/…" required />
        <Campo rotulo="Titulação (opcional)" icone={GraduationCap} name="titulacao" maxLength={100} />
        <Campo rotulo="Instituição de origem (opcional)" icone={Building2} name="instituicao_origem" maxLength={200} />
        <Campo rotulo="Senha" icone={LockKeyhole} name="password1" type="password" autoComplete="new-password" required />
        <Campo rotulo="Confirmação da senha" icone={LockKeyhole} name="password2" type="password" autoComplete="new-password" required />
        {erro && <p role="alert" className="erro">{erro}</p>}
        <button className="primario" disabled={enviando}>{enviando ? 'Criando conta…' : 'Criar conta'}<ArrowRight size={18} /></button>
      </form>
    </>
  )
}