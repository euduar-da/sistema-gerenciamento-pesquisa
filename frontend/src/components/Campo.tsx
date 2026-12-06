import { useId, useState, type ComponentProps } from 'react'
import { Eye, EyeOff, type LucideIcon } from 'lucide-react'

type Props = ComponentProps<'input'> & { rotulo: string; icone: LucideIcon }

export function Campo({ rotulo, icone: Icone, type = 'text', ...props }: Props) {
  const id = useId()
  const [visivel, setVisivel] = useState(false)
  const senha = type === 'password'
  return (
    <div className="campo">
      <label htmlFor={id}>{rotulo}</label>
      <div className="entrada">
        <Icone size={19} aria-hidden="true" />
        <input {...props} id={id} type={senha && visivel ? 'text' : type} />
        {senha && (
          <button className="olho" type="button" aria-label={visivel ? 'Ocultar ' + rotulo.toLowerCase() : 'Mostrar ' + rotulo.toLowerCase()} onClick={() => setVisivel(!visivel)}>
            {visivel ? <EyeOff size={19} /> : <Eye size={19} />}
          </button>
        )}
      </div>
    </div>
  )
}
