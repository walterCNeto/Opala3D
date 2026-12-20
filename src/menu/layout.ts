/**
 * Layout do menu em painéis flutuantes (lote UX1): posição, tamanho e estado de cada painel,
 * a ordem de empilhamento e a persistência no navegador. Só interface: nada daqui toca a cena.
 */
import { create } from 'zustand'

export type ModoId = 'peca' | 'funcionamento' | 'circuitos' | 'interior' | 'linhas' | 'catalogo' | 'quiz' | 'montagem' | 'ajustes'

/** Ordem da barra de ícones; a tecla de cada modo é a posição + 1. */
export const MODOS: { id: ModoId; nome: string; tecla: string }[] = [
  { id: 'peca', nome: 'Peça', tecla: '1' },
  { id: 'funcionamento', nome: 'Funcionamento', tecla: '2' },
  { id: 'circuitos', nome: 'Circuitos', tecla: '3' },
  { id: 'interior', nome: 'Interior', tecla: '4' },
  { id: 'linhas', nome: 'Linhas', tecla: '5' },
  { id: 'catalogo', nome: 'Catálogo', tecla: '6' },
  { id: 'quiz', nome: 'Quiz', tecla: '7' },
  { id: 'montagem', nome: 'Montagem', tecla: '8' },
  { id: 'ajustes', nome: 'Ajustes', tecla: '9' },
]

export const BARRA = 48
export const BARRA_H = 56
export const LARGURA_MIN = 320
export const LARGURA_PADRAO = 400
export const ALTURA_MIN = 160
export const FRACAO_ALTURA_MAX = 0.9
/** Abaixo desta largura a barra desce e o painel vira gaveta. */
export const LIMITE_GAVETA = 768
const CHAVE = 'opala3d.menu.v1'
/** Só estes modos reabrem sozinhos na próxima visita; os outros dependem do estado da cena. */
const REABRE = new Set<ModoId>(['interior', 'linhas', 'catalogo', 'ajustes'])

export type Viewport = { w: number; h: number }
export type Gaveta = 'meia' | 'cheia'
export type PainelEstado = {
  aberto: boolean
  /** null até o painel abrir pela primeira vez (aí vem da posição padrão). */
  x: number | null
  y: number | null
  w: number
  /** null = altura do conteúdo, até 90% da tela. */
  h: number | null
  fixado: boolean
  recolhido: boolean
  z: number
}
export type Retangulo = { id: ModoId; x: number; y: number; w: number; h: number | null; fixado: boolean; recolhido: boolean; z: number }

export const estreito = (vp: Viewport) => vp.w < LIMITE_GAVETA
const entre = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v))

export function alturaMax(vp: Viewport) {
  return Math.max(ALTURA_MIN, Math.floor(vp.h * FRACAO_ALTURA_MAX))
}

export function limitarTamanho(w: number, h: number | null, vp: Viewport): { w: number; h: number | null } {
  const larguraMax = Math.max(LARGURA_MIN, vp.w - BARRA)
  return { w: entre(w, LARGURA_MIN, larguraMax), h: h === null ? null : entre(h, ALTURA_MIN, alturaMax(vp)) }
}

/** O painel não sai da tela: sobra sempre um pedaço da barra de título para pegar. */
export function limitarPosicao(x: number, y: number, w: number, vp: Viewport) {
  return { x: entre(x, BARRA, Math.max(BARRA, vp.w - Math.min(w, 96))), y: entre(y, 0, Math.max(0, vp.h - 44)) }
}

export function posicaoPadrao(id: ModoId, vp: Viewport) {
  if (id === 'peca') return limitarPosicao(vp.w - LARGURA_PADRAO - 12, 12, LARGURA_PADRAO, vp)
  const i = MODOS.findIndex((m) => m.id === id) % 4
  return limitarPosicao(BARRA + 12 + i * 30, 12 + i * 30, LARGURA_PADRAO, vp)
}

export function alturaGaveta(g: Gaveta, vp: Viewport) {
  const livre = vp.h - BARRA_H
  return g === 'cheia' ? livre : Math.round(livre / 2)
}

/** Ao soltar a gaveta, ela encaixa na meia tela ou na tela cheia, a que estiver mais perto. */
export function encaixeDaGaveta(altura: number, vp: Viewport): Gaveta {
  const meia = alturaGaveta('meia', vp)
  const cheia = alturaGaveta('cheia', vp)
  return altura > (meia + cheia) / 2 ? 'cheia' : 'meia'
}

export const painelDaFrente = (paineis: Record<ModoId, PainelEstado>): ModoId | null => {
  let melhor: ModoId | null = null
  for (const m of MODOS) if (paineis[m.id].aberto && (melhor === null || paineis[m.id].z > paineis[melhor].z)) melhor = m.id
  return melhor
}

/**
 * Onde cada painel aberto fica na tela. Fixados ocupam a altura cheia, lado a lado depois da barra;
 * na tela estreita só existe a gaveta (a mesma para todos; só o da frente aparece).
 */
export function disposicao(paineis: Record<ModoId, PainelEstado>, vp: Viewport, gaveta: Gaveta): Retangulo[] {
  const abertos = MODOS.filter((m) => paineis[m.id].aberto).map((m) => ({ id: m.id, p: paineis[m.id] }))
  if (estreito(vp)) {
    const h = alturaGaveta(gaveta, vp)
    return abertos.map(({ id, p }) => ({ id, x: 0, y: vp.h - BARRA_H - h, w: vp.w, h, fixado: false, recolhido: p.recolhido, z: p.z }))
  }
  let doca = BARRA
  return abertos.map(({ id, p }) => {
    const { w, h } = limitarTamanho(p.w, p.h, vp)
    if (p.fixado) {
      const r = { id, x: doca, y: 0, w, h: p.recolhido ? null : vp.h, fixado: true, recolhido: p.recolhido, z: p.z }
      doca += w
      return r
    }
    const pos = p.x === null || p.y === null ? posicaoPadrao(id, vp) : limitarPosicao(p.x, p.y, w, vp)
    return { id, ...pos, w, h, fixado: false, recolhido: p.recolhido, z: p.z }
  })
}

const vazio = (z: number): PainelEstado => ({ aberto: false, x: null, y: null, w: LARGURA_PADRAO, h: null, fixado: false, recolhido: false, z })
const inicial = () => Object.fromEntries(MODOS.map((m, i) => [m.id, vazio(i)])) as Record<ModoId, PainelEstado>

const armazenamento = (): Storage | null => {
  try {
    return globalThis.localStorage ?? null
  } catch {
    return null
  }
}

const numero = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null)

/** Lê o que foi salvo, descartando o que estiver malformado. */
export function lerSalvo(): { paineis: Partial<Record<ModoId, Partial<PainelEstado>>>; gaveta?: Gaveta } | null {
  try {
    const bruto = armazenamento()?.getItem(CHAVE)
    if (!bruto) return null
    const dados = JSON.parse(bruto)
    if (!dados || typeof dados !== 'object' || typeof dados.paineis !== 'object' || !dados.paineis) return null
    const paineis: Partial<Record<ModoId, Partial<PainelEstado>>> = {}
    for (const m of MODOS) {
      const d = dados.paineis[m.id]
      if (!d || typeof d !== 'object') continue
      const p: Partial<PainelEstado> = {}
      const x = numero(d.x), y = numero(d.y), w = numero(d.w)
      if (x !== null && y !== null) Object.assign(p, { x, y })
      if (w !== null) p.w = w
      p.h = numero(d.h)
      p.fixado = d.fixado === true
      p.recolhido = d.recolhido === true
      p.aberto = REABRE.has(m.id) && d.aberto === true
      paineis[m.id] = p
    }
    return { paineis, gaveta: dados.gaveta === 'cheia' ? 'cheia' : 'meia' }
  } catch {
    return null
  }
}

type Layout = {
  paineis: Record<ModoId, PainelEstado>
  proximoZ: number
  viewport: Viewport
  gaveta: Gaveta
  buscaAberta: boolean
  /** Muda a cada pedido de busca, para o campo tomar o foco de novo. */
  buscaN: number
  setViewport: (vp: Viewport) => void
  /** Lê o localStorage; na primeira visita (nada salvo) em tela larga, só o Ajustes abre. */
  restaurar: () => void
  abrir: (id: ModoId) => void
  fechar: (id: ModoId) => void
  trazer: (id: ModoId) => void
  mover: (id: ModoId, x: number, y: number) => void
  redimensionar: (id: ModoId, w: number, h: number) => void
  fixar: (id: ModoId) => void
  recolher: (id: ModoId) => void
  setGaveta: (g: Gaveta) => void
  abrirBusca: () => void
  fecharBusca: () => void
}

/** Grava o que sobrevive à visita: geometria de todos e, dos modos que reabrem, o aberto/fechado. */
function gravar(l: Pick<Layout, 'paineis' | 'gaveta'>) {
  try {
    const paineis = Object.fromEntries(
      MODOS.map((m) => {
        const { aberto, x, y, w, h, fixado, recolhido } = l.paineis[m.id]
        return [m.id, { aberto: REABRE.has(m.id) && aberto, x, y, w, h, fixado, recolhido }]
      }),
    )
    armazenamento()?.setItem(CHAVE, JSON.stringify({ paineis, gaveta: l.gaveta }))
  } catch {
    /* navegador sem armazenamento: o menu funciona do mesmo jeito, só não lembra */
  }
}

export const useLayout = create<Layout>((set, get) => {
  /** aplica a mudança, grava e devolve */
  const mudar = (f: (s: Layout) => Partial<Layout>) => {
    set(f)
    gravar(get())
  }
  const editar = (id: ModoId, f: (p: PainelEstado, s: Layout) => Partial<PainelEstado>) =>
    mudar((s) => ({ paineis: { ...s.paineis, [id]: { ...s.paineis[id], ...f(s.paineis[id], s) } } }))
  return {
    paineis: inicial(),
    proximoZ: MODOS.length,
    viewport: { w: 1280, h: 720 },
    gaveta: 'meia',
    buscaAberta: false,
    buscaN: 0,
    setViewport: (viewport) => set({ viewport }),
    restaurar: () => {
      const salvo = lerSalvo()
      const { viewport } = get()
      const paineis = inicial()
      if (salvo) {
        for (const m of MODOS) paineis[m.id] = { ...paineis[m.id], ...salvo.paineis[m.id] }
        set({ paineis, gaveta: salvo.gaveta ?? 'meia' })
      } else {
        if (!estreito(viewport)) paineis.ajustes = { ...paineis.ajustes, aberto: true, ...posicaoPadrao('ajustes', viewport) }
        set({ paineis })
      }
    },
    abrir: (id) =>
      mudar((s) => {
        const p = s.paineis[id]
        const pos = p.x === null || p.y === null ? posicaoPadrao(id, s.viewport) : {}
        const z = s.proximoZ + 1
        return { proximoZ: z, paineis: { ...s.paineis, [id]: { ...p, aberto: true, recolhido: false, z, ...pos } } }
      }),
    fechar: (id) => editar(id, () => ({ aberto: false })),
    trazer: (id) =>
      mudar((s) => {
        if (s.paineis[id].z === s.proximoZ) return s
        const z = s.proximoZ + 1
        return { proximoZ: z, paineis: { ...s.paineis, [id]: { ...s.paineis[id], z } } }
      }),
    mover: (id, x, y) => editar(id, (p, s) => limitarPosicao(x, y, p.w, s.viewport)),
    redimensionar: (id, w, h) => editar(id, (_p, s) => limitarTamanho(w, h, s.viewport)),
    fixar: (id) => editar(id, (p) => ({ fixado: !p.fixado, recolhido: false })),
    recolher: (id) => editar(id, (p) => ({ recolhido: !p.recolhido })),
    setGaveta: (gaveta) => mudar(() => ({ gaveta })),
    abrirBusca: () => set((s) => ({ buscaAberta: true, buscaN: s.buscaN + 1 })),
    fecharBusca: () => set({ buscaAberta: false }),
  }
})
