import type { Box3 } from 'three'
import { create } from 'zustand'
import { ajustarCorte } from './corte'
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
  /** Nenhum ângulo livre no último enquadramento: o elevador esmaece junto com o resto durante o foco. */
  elevadorNaFrente: boolean
  setElevadorNaFrente: (v: boolean) => void
  /** Peças mantidas em foco pelo "Isolar" até "Mostrar tudo". */
  isolado: string[] | null
  isolar: () => void
  mostrarTudo: () => void
  /** Diferente de 0 enquanto o painel avisa que o corte foi movido; muda a cada ajuste. */
  avisoCorte: number
  /** Se o corte ativo tira algo da caixa das peças, leva o plano para além dela. */
  mostrarNoCorte: (caixa: Box3) => void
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
  elevadorNaFrente: false,
  setElevadorNaFrente: (elevadorNaFrente) => set({ elevadorNaFrente }),
  isolado: null,
  avisoCorte: 0,
  // isola o grupo do destaque a que a selecionada pertence (par _e/_d) ou só ela
  isolar: () =>
    set((s) => {
      const id = s.selecionada
      if (!id) return s
      return { isolado: s.destaque?.ids.includes(id) ? s.destaque.ids : [id] }
    }),
  // também encerra um pulso em andamento; o n do destaque continua contando
  mostrarTudo: () => set((s) => ({ isolado: null, destaque: s.destaque && { ...s.destaque, inicio: -Infinity } })),
  mostrarNoCorte: (caixa) =>
    set((s) => {
      const corteX = s.corteAtivo ? ajustarCorte(s.corteX, caixa) : null
      return corteX === null ? s : { corteX, avisoCorte: s.avisoCorte + 1 }
    }),
  // seleciona a primeira peça, religa os sistemas das ligadas e pede o destaque
  verNo3D: (ids) =>
    set((s) => {
      if (!ids.length) return s
      const visiveis = { ...s.visiveis }
      for (const p of pecas) if (ids.includes(p.id)) visiveis[p.sistema] = true
      return {
        selecionada: ids[0],
        visiveis,
        destaque: { ids, n: (s.destaque?.n ?? 0) + 1, inicio: performance.now() },
        // com o isolamento ligado, o foco passa para o novo pedido
        isolado: s.isolado && ids,
        avisoCorte: 0,
        elevadorNaFrente: false,
      }
    }),
  selecionar: (id) => set({ selecionada: id, avisoCorte: 0 }),
  toggleSistema: (id) => set((s) => ({ visiveis: { ...s.visiveis, [id]: !s.visiveis[id] } })),
  setExplodir: (explodir) => set({ explodir }),
  setRaioX: (raioX) => set({ raioX }),
  setCorteAtivo: (corteAtivo) => set({ corteAtivo, avisoCorte: 0 }),
  // mexer no slider já liga o corte
  setCorteX: (corteX) => set({ corteX, corteAtivo: true, avisoCorte: 0 }),
  verPorBaixo: () => set((s) => ({ porBaixo: s.porBaixo + 1 })),
}))
