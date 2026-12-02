import { useState } from 'react'
import { pecasDoItem, type Figura, type ItemFigura } from './data'
import { filtrarItens } from './figuras'
import { useStore } from './store'

type ItensProps = { fig: string; itens: ItemFigura[]; aoVer?: () => void }

function Itens({ fig, itens, aoVer }: ItensProps) {
  const verNo3D = useStore((s) => s.verNo3D)
  return (
    <ol className="itens">
      {itens.map((i) => {
        const ids = pecasDoItem(fig, i.item)
        const classes = [ids.length ? 'com-peca' : 'sem-peca', i.revisar && 'revisar'].filter(Boolean).join(' ')
        return (
          <li key={i.id} value={i.item} className={classes}>
            {ids.length ? (
              <button
                className="ver3d"
                title="Ver no 3D"
                onClick={() => {
                  aoVer?.()
                  verNo3D(ids)
                }}
              >
                {i.nome}
                <IconeVer3D />
              </button>
            ) : (
              i.nome
            )}
          </li>
        )
      })}
    </ol>
  )
}

/** Cubo em perspectiva: "ver no 3D". */
function IconeVer3D() {
  return (
    <svg viewBox="0 0 16 16" width="13" height="13" role="img" aria-label="ver no 3D">
      <path
        d="M8 1.5 14 5v6l-6 3.5L2 11V5zM2 5l6 3.5L14 5M8 8.5v6"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinejoin="round"
      />
    </svg>
  )
}

type ListaProps = {
  figura: Figura
  /** começa mostrando só este item */
  item?: number
  /** chamado antes de ir ao 3D (o visualizador se fecha) */
  aoVer?: () => void
}

/** Itens do catálogo com busca por nome: peças primeiro, fixadores recolhidos. */
export function ListaItens({ figura, item, aoVer }: ListaProps) {
  const [busca, setBusca] = useState('')
  const [abertos, setAbertos] = useState(false)
  const [so, setSo] = useState(item)
  const achados = so === undefined ? filtrarItens(figura.itens, busca) : figura.itens.filter((i) => i.item === so)
  const pecas = achados.filter((i) => i.classe === 'peca')
  const fixadores = achados.filter((i) => i.classe === 'fixador_vedacao')
  const buscando = so !== undefined || busca.trim() !== ''

  return (
    <>
      <input
        type="search"
        className="busca"
        placeholder="Buscar item pelo nome"
        aria-label="Buscar item pelo nome"
        value={busca}
        onChange={(e) => {
          setSo(undefined)
          setBusca(e.target.value)
        }}
      />
      {so !== undefined && (
        <p>
          Mostrando só o item {so}.{' '}
          <button className="link" onClick={() => setSo(undefined)}>
            Mostrar todos
          </button>
        </p>
      )}
      {buscando && achados.length === 0 && <p>Nenhum item encontrado.</p>}
      <Itens fig={figura.fig} itens={pecas} aoVer={aoVer} />
      {figura.itens_faltando && figura.itens_faltando.length > 0 && (
        <p className="aviso">Itens sem leitura: {figura.itens_faltando.join(', ')}</p>
      )}
      {fixadores.length > 0 && (
        // durante a busca os fixadores encontrados ficam à mostra
        <details open={buscando || abertos}>
          <summary
            onClick={(e) => {
              e.preventDefault()
              if (!buscando) setAbertos(!abertos)
            }}
          >
            ver fixadores ({fixadores.length})
          </summary>
          <Itens fig={figura.fig} itens={fixadores} aoVer={aoVer} />
        </details>
      )}
    </>
  )
}
