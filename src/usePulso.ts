import { useEffect, useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Color, type Mesh, type MeshStandardMaterial, type Object3D } from 'three'
import { DURACAO_PULSO, intensidadePulso } from './enquadrar'
import { useStore } from './store'

const COR_PULSO = new Color('#ffb000')

type Original = { cor: Color; intensidade: number }

/** Pulsa o emissive dos materiais da peça enquanto ela está no destaque e devolve os valores originais. */
export function usePulso(grupo: RefObject<Object3D | null>, id: string) {
  const destaque = useStore((s) => (s.destaque?.ids.includes(id) ? s.destaque : null))
  const originais = useRef(new Map<MeshStandardMaterial, Original>())

  const restaurar = () => {
    for (const [m, o] of originais.current) {
      m.emissive.copy(o.cor)
      m.emissiveIntensity = o.intensidade
    }
    originais.current.clear()
  }
  // saiu do destaque antes de o pulso acabar
  useEffect(() => restaurar, [destaque])

  useFrame(() => {
    if (!destaque) return
    const t = (performance.now() - destaque.inicio) / 1000
    if (t >= DURACAO_PULSO) return restaurar()
    // percorre a cada quadro: raio-X, corte e a chegada do glb trocam os materiais
    grupo.current?.traverse((o) => {
      if (!(o as Mesh).isMesh) return
      for (const m of [(o as Mesh).material].flat() as MeshStandardMaterial[]) {
        if (!m.emissive) continue
        if (!originais.current.has(m)) originais.current.set(m, { cor: m.emissive.clone(), intensidade: m.emissiveIntensity })
        m.emissive.copy(COR_PULSO)
        m.emissiveIntensity = intensidadePulso(t)
      }
    })
  })
}
