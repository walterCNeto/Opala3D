import { useState } from 'react'
import type { Figura, ItemFigura } from './data'
import { filtrarItens } from './figuras'

function Itens({ itens }: { itens: ItemFigura[] }) {
  return (
    <ol className="itens">
      {itens.map((i) => (
        <li key={i.id} value={i.item} className={i.revisar ? 'revisar' : undefined}>
          {i.nome}
        </li>
      ))}
    </ol>
  )
}

/** Itens do catálogo com busca por nome: peças primeiro, fixadores recolhidos. */
export function ListaItens({ figura }: { figura: Figura }) {
  const [busca, setBusca] = useState('')
  const [abertos, setAbertos] = useState(false)
  const achados = filtrarItens(figura.itens, busca)
  const pecas = achados.filter((i) => i.classe === 'peca')
  const fixadores = achados.filter((i) => i.classe === 'fixador_vedacao')
  const buscando = busca.trim() !== ''

  return (
    <>
      <input
        type="search"
        className="busca"
        placeholder="Buscar item pelo nome"
        aria-label="Buscar item pelo nome"
        value={busca}
        onChange={(e) => setBusca(e.target.value)}
      />
      {buscando && achados.length === 0 && <p>Nenhum item encontrado.</p>}
      <Itens itens={pecas} />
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
          <Itens itens={fixadores} />
        </details>
      )}
    </>
  )
}
