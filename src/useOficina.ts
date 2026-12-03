import { create } from 'zustand'
import type { Object3D } from 'three'
import { cenarioNaTela } from './cenario'
import { useStore } from './store'

/** Partes do oficina.glb, separadas por quem as move. */
export type PartesOficina = { cenario: Object3D; elevFixo: Object3D; elevCarro: Object3D; funil: Object3D }

export const useOficina = create<{ partes: PartesOficina | null; falhou: boolean }>(() => ({ partes: null, falhou: false }))

export function useCenario() {
  const escolha = useStore((s) => s.cenario)
  const pronta = useOficina((s) => !!s.partes)
  return cenarioNaTela(escolha, pronta)
}
