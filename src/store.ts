import { create } from 'zustand'
import { sistemas } from './data'

type State = {
  selecionada: string | null
  visiveis: Record<string, boolean>
  explodir: number
  raioX: boolean
  corteAtivo: boolean
  corteX: number
  porBaixo: number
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
  selecionar: (id) => set({ selecionada: id }),
  toggleSistema: (id) => set((s) => ({ visiveis: { ...s.visiveis, [id]: !s.visiveis[id] } })),
  setExplodir: (explodir) => set({ explodir }),
  setRaioX: (raioX) => set({ raioX }),
  setCorteAtivo: (corteAtivo) => set({ corteAtivo }),
  // mexer no slider já liga o corte
  setCorteX: (corteX) => set({ corteX, corteAtivo: true }),
  verPorBaixo: () => set((s) => ({ porBaixo: s.porBaixo + 1 })),
}))
