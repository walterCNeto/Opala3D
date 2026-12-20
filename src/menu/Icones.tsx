/** Ícones próprios da barra e dos painéis: traço simples, 24 px, herdam a cor do texto. */
import type { ReactNode } from 'react'
import type { ModoId } from './layout'

const Svg = ({ children }: { children: ReactNode }) => (
  <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
    {children}
  </svg>
)

const DESENHOS: Record<ModoId | 'busca' | 'fixar' | 'recolher' | 'fechar', ReactNode> = {
  // porca sextavada: a peça
  peca: (
    <>
      <path d="M12 3l7.5 4.2v9.6L12 21l-7.5-4.2V7.2z" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  // setas em ciclo: o conjunto em movimento
  funcionamento: (
    <>
      <path d="M20 12a8 8 0 1 1-2.6-5.9" />
      <path d="M20 4v5h-5" />
    </>
  ),
  circuitos: <path d="M13 2.5L5 14h6l-1 7.5L19 10h-6.5z" />,
  // volante
  interior: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="2" />
      <path d="M3.2 11h6.8M14 11h6.8M12 14v7" />
    </>
  ),
  // mangueira com as pontas
  linhas: (
    <>
      <path d="M3 17c4.5 0 4-10 9-10s4.5 10 9 10" />
      <circle cx="3" cy="17" r="1" />
      <circle cx="21" cy="17" r="1" />
    </>
  ),
  catalogo: (
    <>
      <path d="M5 4.5h11a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3z" />
      <path d="M5 17a3 3 0 0 1 3-3h11" />
    </>
  ),
  quiz: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M9.4 9.4a2.6 2.6 0 1 1 3.6 2.4c-.8.4-1 .9-1 1.7" />
      <path d="M12 16.8v.1" />
    </>
  ),
  // chave de boca
  montagem: <path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3.5 17.5l3 3 5.8-5.8a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z" />,
  // controles deslizantes
  ajustes: (
    <>
      <path d="M4 7h9M19 7h1M4 17h1M11 17h9" />
      <circle cx="16" cy="7" r="2.2" />
      <circle cx="8" cy="17" r="2.2" />
    </>
  ),
  busca: (
    <>
      <circle cx="11" cy="11" r="6.5" />
      <path d="M20 20l-4.4-4.4" />
    </>
  ),
  fixar: (
    <>
      <path d="M9 3.5h6l-.8 5.5 3 3.2H6.8L9.8 9z" />
      <path d="M12 12.5V20" />
    </>
  ),
  recolher: <path d="M6 9.5l6 6 6-6" />,
  fechar: <path d="M6.5 6.5l11 11M17.5 6.5l-11 11" />,
}

export const Icone = ({ nome }: { nome: keyof typeof DESENHOS }) => <Svg>{DESENHOS[nome]}</Svg>
