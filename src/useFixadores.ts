import { create } from 'zustand'
import { useStore } from './store'

export type FixadorSelecionado = { peca: string; indice: number }

type Estado = {
  /** Filtro "esconder fixadores". */
  esconder: boolean
  setEsconder: (v: boolean) => void
  /** O fixador clicado (o painel mostra o tipo, a medida, o PN GM e a peça que ele prende). */
  selecionado: FixadorSelecionado | null
  selecionar: (f: FixadorSelecionado | null) => void
}

export const useFixadores = create<Estado>((set) => ({
  esconder: false,
  setEsconder: (esconder) => set((s) => ({ esconder, selecionado: esconder ? null : s.selecionado })),
  selecionado: null,
  // o painel é um só: escolher um fixador tira a seleção da peça
  selecionar: (selecionado) => {
    if (selecionado) useStore.getState().selecionar(null)
    set({ selecionado })
  },
}))

// escolher uma peça (clique, lista, quiz) tira a seleção do fixador
useStore.subscribe((s, antes) => {
  if (s.selecionada && s.selecionada !== antes.selecionada && useFixadores.getState().selecionado) useFixadores.setState({ selecionado: null })
})
