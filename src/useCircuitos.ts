/** Estado do modo "Circuitos". Entrar guarda a vista e sair a devolve. */
import { create } from 'zustand'
import { DESLIGADO, circuitoPorId, estadoInicial, pecasDoCircuito, type Estado } from './circuitos'
import { sistemas } from './data'
import { useStore } from './store'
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
}

/** O motor da animação gira junto quando o circuito o tem funcionando. */
const girar = (e: Estado) => useMotor.setState({ girando: e.motor && e.ignicao === 'ignicao' })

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
    const estado = { ...get().estado, ...parte }
    set({ estado })
    girar(estado)
  },
}))
