/**
 * Estado do modo Funcionamento "Auxiliares" (aba, acelerador, afogador, bomba e partida). O ângulo e a
 * rotação do motor ficam no useMotor: a partida mexe neles por lá e os auxiliares só leem.
 */
import { create } from 'zustand'
import { useMotor } from './useMotor'
import {
  AUX_REPOUSO,
  BOMBA_PARADA,
  CFG,
  estadoPartida,
  giroPinhao,
  passoBomba,
  rpmEquivalente,
  type Aba,
  type Bomba,
  type EstadoAux,
} from './auxiliares'

type Estado = {
  aba: Aba
  /** 0 solto, 1 a fundo (é também a carga do avanço a vácuo) */
  acelerador: number
  /** 0 desligado (borboleta aberta), 1 puxado */
  afogador: number
  bomba: Bomba
  /** segundos desde o botão "dar partida"; null fora da partida */
  partida: number | null
  /** rotação de demonstração que o motor tinha antes da partida */
  rpmAntes: number
  induzido: number
  pinhao: number
  setAba: (a: Aba) => void
  setAcelerador: (v: number) => void
  setAfogador: (v: number) => void
  darPartida: () => void
  avancar: (segundos: number) => void
  reiniciar: () => void
}

const limitar = (v: number) => Math.min(1, Math.max(0, v))
const inicial = {
  acelerador: 0, afogador: 0, bomba: BOMBA_PARADA, partida: null, induzido: 0, pinhao: AUX_REPOUSO.pinhao,
}

export const useAuxiliares = create<Estado>((set, get) => ({
  aba: 'carburador',
  rpmAntes: useMotor.getState().rpm,
  ...inicial,
  setAba: (aba) => set({ aba }),
  setAcelerador: (v) => set({ acelerador: limitar(v) }),
  setAfogador: (v) => set({ afogador: limitar(v) }),
  darPartida: () => {
    const motor = useMotor.getState()
    if (motor.girando || get().partida !== null) return
    set({ partida: 0, rpmAntes: motor.rpm })
  },
  avancar: (segundos) => {
    const s = get()
    const bomba = s.bomba.jato || s.bomba.recente || s.acelerador !== s.bomba.anterior ? passoBomba(s.bomba, s.acelerador, segundos) : s.bomba
    if (s.partida === null) {
      if (bomba !== s.bomba) set({ bomba })
      return
    }
    const t = s.partida + segundos
    const e = estadoPartida(t)
    const motor = useMotor.getState()
    if (e.girandoVolante && !motor.girando) useMotor.setState({ girando: true, rpm: CFG.partida.rpm_demo.partida })
    // o motor pegou: passa para a marcha lenta de demonstração
    if (e.pegou && motor.rpm === CFG.partida.rpm_demo.partida) useMotor.setState({ girando: true, rpm: CFG.partida.rpm_demo.lenta })
    const pinhao = e.solenoide > 0 ? giroPinhao(useMotor.getState().angulo) : s.pinhao
    // a roda livre deixa o induzido parar quando o motor dispara
    const induzido = e.girandoVolante ? pinhao : s.induzido
    set({ bomba, pinhao, induzido, partida: e.fase === 'fim' ? null : t })
  },
  reiniciar: () => {
    // fechar no meio da partida solta o botão: o motor volta a parar
    const { partida, rpmAntes } = get()
    if (partida !== null) useMotor.setState({ girando: false, rpm: rpmAntes })
    set(inicial)
  },
}))

/** Fotografia do instante para as poses e o painel. */
export function estadoAux(): EstadoAux {
  const s = useAuxiliares.getState()
  const { angulo, rpm, girando } = useMotor.getState()
  return {
    virabrequim: angulo,
    rpm: rpmEquivalente(rpm, girando),
    acelerador: s.acelerador,
    afogador: s.afogador,
    jato: s.bomba.jato,
    solenoide: s.partida === null ? 0 : estadoPartida(s.partida).solenoide,
    induzido: s.induzido,
    pinhao: s.pinhao,
  }
}
