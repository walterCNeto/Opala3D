import { create } from 'zustand'
import { pecas, sistemas } from './data'

type State = {
  selecionada: string | null
  visiveis: Record<string, boolean>
  explodir: number
  raioX: boolean
  corteAtivo: boolean
  corteX: number
  porBaixo: number
  /** Último pedido de "ver no 3D": n distingue pedidos repetidos; inicio em ms (performance.now). */
  destaque: { ids: string[]; n: number; inicio: number } | null
  verNo3D: (ids: string[]) => void
  selecionar: (id: string | null) => void
  toggleSistema: (id: string) => void
  setExplodir: (v: number) => void
  setRaioX: (v: boolean) => void
  setCorteAtivo: (v: boolean) => void
  setCorteX: (v: number) => void
  verPorBaixo: () => void
}

export const useStore = create<State>((set) => ({
  selecionada: null,
  visiveis: Object.fromEntries(sistemas.map((s) => [s.id, true])),
  explodir: 0,
  raioX: false,
  corteAtivo: false,
  corteX: 0,
  porBaixo: 0,
  destaque: null,
  // seleciona a primeira peça, religa os sistemas das ligadas e pede o destaque
  verNo3D: (ids) =>
    set((s) => {
      if (!ids.length) return s
      const visiveis = { ...s.visiveis }
      for (const p of pecas) if (ids.includes(p.id)) visiveis[p.sistema] = true
      return { selecionada: ids[0], visiveis, destaque: { ids, n: (s.destaque?.n ?? 0) + 1, inicio: performance.now() } }
    }),
  selecionar: (id) => set({ selecionada: id }),
  toggleSistema: (id) => set((s) => ({ visiveis: { ...s.visiveis, [id]: !s.visiveis[id] } })),
  setExplodir: (explodir) => set({ explodir }),
  setRaioX: (raioX) => set({ raioX }),
  setCorteAtivo: (corteAtivo) => set({ corteAtivo }),
  // mexer no slider já liga o corte
  setCorteX: (corteX) => set({ corteX, corteAtivo: true }),
  verPorBaixo: () => set((s) => ({ porBaixo: s.porBaixo + 1 })),
}))
