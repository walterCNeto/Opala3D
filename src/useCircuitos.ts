/** Estado do modo "Circuitos". Entrar guarda a vista e sair a devolve. */
import { create } from 'zustand'
import { DESLIGADO, circuitoPorId, estadoInicial, pecasDoCircuito, type Estado } from './circuitos'
import { sistemas } from './data'
import { useStore } from './store'
import { CFG } from './auxiliares'
import { SEQUENCIA_PARTIDA } from './eletrica21'
import { useMotor } from './useMotor'

type Vista = Pick<ReturnType<typeof useStore.getState>, 'isolado' | 'visiveis' | 'explodir'> & { girando: boolean }

type Modo = {
  aberto: boolean
  circuito: string | null
  estado: Estado
  antes: Vista | null
  abrir: (circuito?: string) => void
  fechar: () => void
  /** null volta à lista */
  escolher: (circuito: string | null) => void
  mudar: (e: Partial<Estado>) => void
  /** gira a chave pela sequência acessórios, ignição, partida até o motor pegar (a partida solta sozinha) */
  darPartida: () => void
  /** queima (ou troca) o fusível da posição n: o ramo dele fica sem corrente, os outros circuitos seguem */
  alternarFusivel: (n: number) => void
}

/** O motor da animação gira junto quando o circuito o tem funcionando; na partida ele gira só pelo motor de partida (rotação baixa). */
const girar = (e: Estado) => {
  if (e.ignicao === 'partida') useMotor.setState({ girando: true, rpm: CFG.partida.rpm_demo.partida })
  else useMotor.setState({ girando: e.motor && e.ignicao === 'ignicao' })
}

let temporizadores: ReturnType<typeof setTimeout>[] = []
const pararSequencia = () => {
  temporizadores.forEach(clearTimeout)
  temporizadores = []
}

export const useCircuitos = create<Modo>((set, get) => ({
  aberto: false,
  circuito: null,
  estado: DESLIGADO,
  antes: null,
  abrir: (circuito) => {
    if (!get().aberto) {
      const { isolado, visiveis, explodir } = useStore.getState()
      set({ aberto: true, antes: { isolado, visiveis, explodir, girando: useMotor.getState().girando } })
      useStore.setState({
        selecionada: null,
        abertura: null,
        destaque: null,
        isolado: null,
        explodir: 0,
        visiveis: Object.fromEntries(sistemas.map((s) => [s.id, true])),
      })
    }
    get().escolher(circuito ?? null)
  },
  fechar: () => {
    const { aberto, antes } = get()
    if (!aberto) return
    pararSequencia()
    set({ aberto: false, circuito: null, estado: DESLIGADO, antes: null })
    if (!antes) return
    const { girando, ...vista } = antes
    useStore.setState({ ...vista, selecionada: null, abertura: null })
    useMotor.setState({ girando })
  },
  escolher: (id) => {
    const c = id ? circuitoPorId.get(id) : undefined
    const estado = c ? estadoInicial(c.id) : DESLIGADO
    set({ circuito: c?.id ?? null, estado })
    useStore.setState({ isolado: c ? pecasDoCircuito(c) : null, selecionada: null, abertura: null })
    girar(estado)
  },
  mudar: (parte) => {
    if ('ignicao' in parte || 'motor' in parte) pararSequencia()
    const estado = { ...get().estado, ...parte }
    set({ estado })
    girar(estado)
  },
  darPartida: () => {
    pararSequencia()
    get().mudar({ ignicao: 'desligada', motor: false })
    let t = 0
    for (const p of SEQUENCIA_PARTIDA) {
      const aplicar = () => {
        const estado = { ...get().estado, ignicao: p.chave, motor: p.motor }
        set({ estado })
        girar(estado)
      }
      temporizadores.push(setTimeout(aplicar, t * 1000))
      t += p.duracao
    }
  },
  alternarFusivel: (n) => {
    const q = get().estado.queimados ?? []
    get().mudar({ queimados: q.includes(n) ? q.filter((x) => x !== n) : [...q, n].sort((a, b) => a - b) })
  },
}))
