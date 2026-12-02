import { useEffect, useRef, useState } from 'react'
import type { Figura } from './data'
import { AVISO_SEM_FIGURAS, VISTA_INICIAL, aplicarZoom, carregarIndice, urlFigura } from './figuras'
import { ListaItens } from './ListaItens'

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
    <Visor
      url={url}
      titulo={tituloFigura(figura.fig, figura)}
      figura={figura}
      item={item}
      semImagem={() => setUrl(null)}
      fechar={fechar}
    />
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
      {aberto && <Visor url={url} titulo={titulo} figura={figura} fechar={() => setAberto(false)} />}
    </>
  )
}

type VisorProps = {
  url: string | null
  titulo: string
  figura?: Figura
  /** lista aberta já filtrada neste item */
  item?: number
  semImagem?: () => void
  fechar: () => void
}

/** Sobreposição com zoom (roda do mouse) e arraste. */
function Visor({ url, titulo, figura, item, semImagem, fechar }: VisorProps) {
  const dialogo = useRef<HTMLDialogElement>(null)
  const area = useRef<HTMLDivElement>(null)
  const [vista, setVista] = useState(VISTA_INICIAL)

  // <dialog> modal: fica acima dos painéis e prende o foco
  useEffect(() => {
    const d = dialogo.current!
    if (!d.open) d.showModal()
  }, [])

  // listener nativo: o onWheel do React é passivo e não deixa chamar preventDefault
  useEffect(() => {
    const el = area.current!
    const roda = (e: WheelEvent) => {
      e.preventDefault()
      const r = el.getBoundingClientRect()
      const px = e.clientX - r.left - r.width / 2
      const py = e.clientY - r.top - r.height / 2
      setVista((v) => aplicarZoom(v, Math.exp(-e.deltaY * 0.0015), px, py))
    }
    el.addEventListener('wheel', roda, { passive: false })
    return () => el.removeEventListener('wheel', roda)
  }, [])

  return (
    <dialog
      ref={dialogo}
      className="visor"
      aria-label={titulo}
      onClose={fechar}
      onKeyDown={(e) => {
        // no campo de busca o Esc também fecha, em vez de só limpar o texto
        if (e.key === 'Escape') {
          e.preventDefault()
          fechar()
        }
      }}
    >
      <header>
        <h2>{titulo}</h2>
        <button className="fechar" onClick={fechar} aria-label="Fechar figura">
          ×
        </button>
      </header>
      <div
        ref={area}
        className="area"
        onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
        onPointerMove={(e) => {
          if (!e.currentTarget.hasPointerCapture(e.pointerId)) return
          const { movementX, movementY } = e
          setVista((v) => ({ ...v, x: v.x + movementX, y: v.y + movementY }))
        }}
        onDoubleClick={() => setVista(VISTA_INICIAL)}
      >
        {url === null ? (
          <p className="sem-figura">{AVISO_SEM_FIGURAS}</p>
        ) : (
          <img
            src={url}
            alt={titulo}
            draggable={false}
            onError={semImagem}
            style={{ transform: `translate(${vista.x}px, ${vista.y}px) scale(${vista.escala})` }}
          />
        )}
      </div>
      <div className="lateral">{figura && <ListaItens figura={figura} item={item} aoVer={fechar} />}</div>
    </dialog>
  )
}
