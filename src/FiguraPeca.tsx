import { Suspense, lazy, useEffect, useState } from 'react'
import type { Figura } from './data'
import { AVISO_SEM_FIGURAS, carregarIndice, urlFigura } from './figuras'

/** O visualizador só é baixado quando alguém abre uma figura. */
const Visor = lazy(() => import('./Visor'))

/** undefined = consultando; null = sem imagem. */
function useUrlFigura(refFig: string) {
  const [url, setUrl] = useState<string | null>()
  useEffect(() => {
    let ativo = true
    void carregarIndice().then((indice) => ativo && setUrl((indice && urlFigura(refFig, indice)) ?? null))
    return () => {
      ativo = false
    }
  }, [refFig])
  return [url, setUrl] as const
}

const tituloFigura = (refFig: string, figura?: Figura) =>
  figura ? `Fig. ${refFig} — ${figura.titulo}` : `Fig. ${refFig}`

/** Visualizador aberto direto num item; sem a imagem, ainda mostra a lista. */
export function VisorItem({ figura, item, fechar }: { figura: Figura; item: number; fechar: () => void }) {
  const [url, setUrl] = useUrlFigura(figura.fig)
  if (url === undefined) return null
  return (
    <Suspense fallback={null}>
      <Visor
        url={url}
        titulo={tituloFigura(figura.fig, figura)}
        figura={figura}
        item={item}
        semImagem={() => setUrl(null)}
        fechar={fechar}
      />
    </Suspense>
  )
}

/** Miniatura da figura do manual; o clique abre o visualizador. */
export function FiguraPeca({ refFig, figura }: { refFig: string; figura?: Figura }) {
  const [url, setUrl] = useUrlFigura(refFig)
  const [aberto, setAberto] = useState(false)
  const titulo = tituloFigura(refFig, figura)

  if (url === undefined) return null
  if (url === null) return <p className="aviso">{AVISO_SEM_FIGURAS}</p>
  return (
    <>
      <button className="miniatura" onClick={() => setAberto(true)} aria-label={`Ampliar ${titulo}`}>
        <img src={url} alt={titulo} onError={() => setUrl(null)} />
      </button>
      {aberto && (
        <Suspense fallback={null}>
          <Visor url={url} titulo={titulo} figura={figura} fechar={() => setAberto(false)} />
        </Suspense>
      )}
    </>
  )
}
