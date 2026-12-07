/** Acende peças (ou sub-nodes delas, como os fusíveis) pelo emissive dos materiais próprios. */
import { useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Color, type Mesh, type MeshStandardMaterial, type Object3D } from 'three'
import { create } from 'zustand'

export type Brilho = {
  /** sem cor, o material brilha na própria (fios) */
  cor?: string
  forca: number
  /** piscadas por segundo */
  pisca?: number
}

/** Chave: id da peça ou nome do sub-node. */
export const useBrilho = create<{ alvos: Map<string, Brilho> }>(() => ({ alvos: new Map() }))

type Original = { cor: Color; forca: number }
const temp = new Color()

/** O alvo mais próximo da malha: ela mesma, um ancestral nomeado ou a peça. */
function alvoDe(o: Object3D, raiz: Object3D, id: string, alvos: Map<string, Brilho>) {
  for (let n: Object3D | null = o; n && n !== raiz; n = n.parent) {
    const a = n.name && alvos.get(n.name.replace(/__q$/, ''))
    if (a) return a
  }
  return alvos.get(id)
}

export function useAcender(grupo: RefObject<Object3D | null>, id: string) {
  const originais = useRef(new Map<MeshStandardMaterial, Original>())

  useFrame(() => {
    const { alvos } = useBrilho.getState()
    const g = grupo.current
    if (!g || (!alvos.size && !originais.current.size)) return
    // a caixa tem alvos nos sub-nodes (fusíveis)
    if (!alvos.has(id) && !originais.current.size && id !== 'caixa_fusiveis') return
    const t = performance.now() / 1000
    g.traverse((o) => {
      if (!(o as Mesh).isMesh) return
      const alvo = alvoDe(o, g, id, alvos)
      for (const m of [(o as Mesh).material].flat() as MeshStandardMaterial[]) {
        if (!m.emissive || m.userData.semBrilho) continue
        const antes = originais.current.get(m)
        if (!alvo) {
          if (!antes) continue
          m.emissive.copy(antes.cor)
          m.emissiveIntensity = antes.forca
          originais.current.delete(m)
          continue
        }
        if (!antes) originais.current.set(m, { cor: m.emissive.clone(), forca: m.emissiveIntensity })
        const apagado = alvo.pisca && (t * alvo.pisca) % 1 >= 0.5
        m.emissive.copy(alvo.cor ? temp.set(alvo.cor) : m.color)
        m.emissiveIntensity = apagado ? 0.05 : alvo.forca
      }
    })
  })
}
