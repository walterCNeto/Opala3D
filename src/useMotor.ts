import { useCallback, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import type { Group, Object3D } from 'three'
import { create } from 'zustand'
import type { Peca } from './data'
import { CICLO, poseInstancia, posePeca } from './motor'
import { MM } from './scene'

export const RPM_MIN = 10
export const RPM_MAX = 300

type EstadoMotor = {
  girando: boolean
  /** Rotação de demonstração do virabrequim. */
  rpm: number
  /** Ângulo do virabrequim no ciclo, 0–720 graus. */
  angulo: number
  alternar: () => void
  setRpm: (v: number) => void
  /** Posiciona o virabrequim à mão (e para o motor). */
  setAngulo: (v: number) => void
  avancar: (segundos: number) => void
}

/** Separado do store do app: o ângulo muda a cada quadro. */
export const useMotor = create<EstadoMotor>((set) => ({
  girando: false,
  rpm: 30,
  angulo: 0,
  alternar: () => set((s) => ({ girando: !s.girando })),
  setRpm: (v) => set({ rpm: Math.min(RPM_MAX, Math.max(RPM_MIN, v)) }),
  setAngulo: (angulo) => set({ angulo, girando: false }),
  avancar: (segundos) => set((s) => (s.girando ? { angulo: (s.angulo + segundos * s.rpm * 6) % CICLO } : s)),
}))

/** Ref do grupo que leva a peça inteira à pose do ângulo atual. */
export function useMovimento(id: string) {
  const grupo = useRef<Group>(null)
  useFrame(() => {
    const g = grupo.current
    if (!g) return
    const pose = posePeca(id, useMotor.getState().angulo)
    if (!pose) return
    g.position.set(pose.t[0] * MM, pose.t[1] * MM, pose.t[2] * MM)
    g.rotation.x = pose.rotX
  })
  return grupo
}

/**
 * Peça com instâncias: devolve, para cada cópia do node ("<id>__<k>"), a ref que a move em torno da
 * posição que ela tem no glb.
 */
export function useMovimentoInstancias(p: Peca) {
  const malhas = useRef(new Map<number, { alvo: Object3D; base: Object3D }>())
  useFrame(() => {
    if (!p.instancias) return
    const { angulo } = useMotor.getState()
    for (const [k, { alvo, base }] of malhas.current) {
      const pose = poseInstancia(p.id, p.instancias[k], angulo)
      alvo.position.set(
        base.position.x + pose.desloc[0] * MM,
        base.position.y + pose.desloc[1] * MM,
        base.position.z + pose.desloc[2] * MM,
      )
      alvo.rotation.x = pose.rotX
      alvo.scale.y = pose.escalaY
    }
  })
  return useCallback(
    (base: Object3D) => {
      if (!p.instancias) return undefined
      const k = Number(base.name.split('__')[1])
      return (alvo: Object3D | null) => {
        if (alvo) malhas.current.set(k, { alvo, base })
        else malhas.current.delete(k)
      }
    },
    [p],
  )
}
