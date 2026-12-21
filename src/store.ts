import type { Box3 } from 'three'
import { create } from 'zustand'
import { aberturas } from './aberturas'
import { mostrarPeca, type Carroceria } from './carroceria'
import { gravarCenario, lerCenario, type Cenario } from './cenario'
import { ajustarCorte, type EixoCorte } from './corte'
import { pecas, sistemas } from './data'

type State = {
  selecionada: string | null
  /** Abertura da lataria própria selecionada junto com o monobloco. */
  abertura: string | null
  /** Aberturas que estão (ou vão ficar) abertas. */
  abertas: Record<string, boolean>
  selecionarAbertura: (id: string) => void
  alternarAbertura: (id: string) => void
  abrirTudo: (v: boolean) => void
  visiveis: Record<string, boolean>
  explodir: number
  raioX: boolean
  corteAtivo: boolean
  /** Posição do plano no eixo escolhido (m). */
  corteX: number
  corteEixo: EixoCorte
  /** O corte não atinge as peças móveis internas do motor, que aparecem inteiras. */
  poupaMoveis: boolean
  setCorteEixo: (v: EixoCorte) => void
  setPoupaMoveis: (v: boolean) => void
  /** Preenche e hachura as faces cortadas (capping por stencil). */
  secaoPreenchida: boolean
  setSecaoPreenchida: (v: boolean) => void
  porBaixo: number
  /** null = sem escolha: a escaneada se o arquivo existir, senão a própria. */
  carroceria: Carroceria | null
  setCarroceria: (v: Carroceria) => void
  /** Cenário escolhido (guardado no navegador). */
  cenario: Cenario
  setCenario: (v: Cenario) => void
  /** Elevador ligado: carro erguido. Desligado: no chão, sobre as rodas. */
  elevador: boolean
  setElevador: (v: boolean) => void
  /** "Ver por baixo" pedido com o carro no chão: o painel avisa e oferece religar. */
  avisoChao: boolean
  /** "Ver por baixo" que espera o carro terminar de subir. */
  porBaixoPendente: boolean
  religarEVerPorBaixo: () => void
  carroErguido: () => void
  /** A câmera já se mexeu desde o último destaque: o foco acaba com o pulso. */
  focoSolto: boolean
  soltarFoco: () => void
  /** Último pedido de "ver no 3D": n distingue pedidos repetidos; inicio em ms (performance.now). */
  destaque: { ids: string[]; n: number; inicio: number } | null
  verNo3D: (ids: string[]) => void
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
  /** O raio-X ligado foi o app que ligou, para mostrar uma peça escondida. */
  raioXAuto: boolean
  ligarRaioXAuto: () => void
  setCorteAtivo: (v: boolean) => void
  setCorteX: (v: number) => void
  verPorBaixo: () => void
}

export const useStore = create<State>((set) => ({
  selecionada: null,
  abertura: null,
  abertas: {},
  selecionarAbertura: (abertura) => set({ selecionada: 'monobloco', abertura, avisoCorte: 0 }),
  alternarAbertura: (id) => set((s) => ({ abertas: { ...s.abertas, [id]: !s.abertas[id] } })),
  abrirTudo: (v) => set({ abertas: Object.fromEntries(aberturas.map((a) => [a.id, v])) }),
  visiveis: Object.fromEntries(sistemas.map((s) => [s.id, true])),
  explodir: 0,
  raioX: false,
  raioXAuto: false,
  corteAtivo: false,
  corteX: 0,
  corteEixo: 'x',
  poupaMoveis: true,
  secaoPreenchida: true,
  porBaixo: 0,
  carroceria: null,
  setCarroceria: (carroceria) => set({ carroceria }),
  cenario: lerCenario(),
  setCenario: (cenario) => {
    gravarCenario(cenario)
    set({ cenario })
  },
  elevador: true,
  avisoChao: false,
  porBaixoPendente: false,
  destaque: null,
  focoSolto: false,
  soltarFoco: () => set((s) => (s.destaque && !s.focoSolto ? { focoSolto: true } : s)),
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
  mostrarTudo: () =>
    set((s) => ({ isolado: null, focoSolto: true, destaque: s.destaque && { ...s.destaque, inicio: -Infinity } })),
  mostrarNoCorte: (caixa) =>
    set((s) => {
      const corteX = s.corteAtivo ? ajustarCorte(s.corteX, caixa, s.corteEixo) : null
      return corteX === null ? s : { corteX, avisoCorte: s.avisoCorte + 1 }
    }),
  // seleciona a primeira peça, religa os sistemas das ligadas e pede o destaque
  verNo3D: (ids) =>
    set((s) => {
      if (!ids.length) return s
      const visiveis = { ...s.visiveis }
      for (const p of pecas) if (ids.includes(p.id)) mostrarPeca(visiveis, p)
      return {
        selecionada: ids[0],
        abertura: null,
        visiveis,
        destaque: { ids, n: (s.destaque?.n ?? 0) + 1, inicio: performance.now() },
        focoSolto: false,
        // com o isolamento ligado, o foco passa para o novo pedido
        isolado: s.isolado && ids,
        avisoCorte: 0,
      }
    }),
  selecionar: (id) => set({ selecionada: id, abertura: null, avisoCorte: 0 }),
  toggleSistema: (id) => set((s) => ({ visiveis: { ...s.visiveis, [id]: !s.visiveis[id] } })),
  setExplodir: (explodir) => set({ explodir }),
  setRaioX: (raioX) => set({ raioX, raioXAuto: false }),
  ligarRaioXAuto: () => set({ raioX: true, raioXAuto: true }),
  setCorteAtivo: (corteAtivo) => set({ corteAtivo, avisoCorte: 0 }),
  // mexer no slider já liga o corte
  setCorteX: (corteX) => set({ corteX, corteAtivo: true, avisoCorte: 0 }),
  // cada eixo tem o próprio curso: trocar volta o plano para o meio
  setCorteEixo: (corteEixo) => set({ corteEixo, corteX: 0, corteAtivo: true, avisoCorte: 0 }),
  setPoupaMoveis: (poupaMoveis) => set({ poupaMoveis }),
  setSecaoPreenchida: (secaoPreenchida) => set({ secaoPreenchida }),
  verPorBaixo: () => set((s) => (s.elevador ? { porBaixo: s.porBaixo + 1 } : { avisoChao: true })),
  setElevador: (elevador) => set({ elevador, avisoChao: false, porBaixoPendente: false }),
  religarEVerPorBaixo: () => set({ elevador: true, avisoChao: false, porBaixoPendente: true }),
  carroErguido: () => set((s) => (s.porBaixoPendente ? { porBaixoPendente: false, porBaixo: s.porBaixo + 1 } : s)),
}))
