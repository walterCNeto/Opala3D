/**
 * Estado das linhas (tubos, mangueiras, cabos e chicote): ligar e desligar a camada, mostrar só um sistema, o
 * compressor do ar-condicionado e a temperatura estimada do líquido de arrefecimento. Também calcula quais linhas estão
 * à vista (e, com elas, quais peças 3D antigas ficam escondidas por terem virado linha).
 */
import { create } from 'zustand'
import chicote from '../data/chicote.json'
import { energizado, type Fio } from './circuitos'
import { PRESSAO_MAXIMA, estadoDosFreios } from './freios'
import { ESTADO_PARADO, TERMOSTATO, linhas, passoTemperatura, type EstadoFluxo, type Linha, type SistemaLinha } from './linhas'
import { pecas, type Peca } from './data'
import { visivelPeloSistema } from './carroceria'
import { VOLANTE_MAX } from './chassi'
import { useAuxiliares, estadoAux } from './useAuxiliares'
import { useChassi } from './useChassi'
import { useCircuitos } from './useCircuitos'
import { useFreios } from './useFreios'
import { useMontagem } from './useMontagem'
import { useMotor, RPM_MAX } from './useMotor'
import { useQuiz } from './useQuiz'
import { useStore } from './store'
import { useTransmissao } from './useTransmissao'

type Estado = {
  /** a camada de linhas ligada */
  ligado: boolean
  /** "mostrar só o sistema X"; null = todos */
  so: SistemaLinha | null
  /** o compressor do ar-condicionado ligado (embreagem magnética) */
  compressor: boolean
  selecionada: string | null
  /** ids das linhas à vista agora, e das peças 3D antigas que elas substituem */
  visiveis: ReadonlySet<string>
  substituidas: ReadonlySet<string>
  chave: string
  setLigado: (v: boolean) => void
  setSo: (s: SistemaLinha | null) => void
  setCompressor: (v: boolean) => void
  selecionar: (id: string | null) => void
}

export const useLinhas = create<Estado>((set) => ({
  ligado: true,
  so: null,
  compressor: false,
  selecionada: null,
  visiveis: new Set(),
  substituidas: new Set(),
  chave: '',
  setLigado: (ligado) => set({ ligado }),
  setSo: (so) => set({ so }),
  setCompressor: (compressor) => set({ compressor }),
  selecionar: (selecionada) => set({ selecionada }),
}))

/** Simulação que anda a cada quadro: fica fora do zustand para não acordar o painel 60 vezes por segundo. */
export const simulacao = { temperatura: TERMOSTATO.ambiente }

const pecaPorId = new Map(pecas.map((p) => [p.id, p]))

/** Linhas à vista: camada ligada, sem a vista explodida, o quiz e a montagem, e dentro do foco e dos sistemas ligados. */
export function linhasAVista(): Linha[] {
  const { ligado, so } = useLinhas.getState()
  const { explodir, isolado, visiveis } = useStore.getState()
  if (!ligado || explodir > 0.02 || useQuiz.getState().fase !== 'fechado' || useMontagem.getState().fase !== 'fechado') return []
  return linhas.filter((l) => {
    if (so && l.sistema !== so) return false
    if (isolado && ![l.id, l.origem.peca, l.destino.peca, l.substitui].some((id) => id && isolado.includes(id))) return false
    // a linha segue o sistema das peças que liga; ponta que não é peça (componente de linha) não decide
    const ligadas = [l.origem.peca, l.destino.peca].map((id) => pecaPorId.get(id)).filter((p): p is Peca => !!p)
    return !ligadas.length || ligadas.some((p) => visivelPeloSistema(p, visiveis))
  })
}

function recalcular() {
  const lista = linhasAVista()
  const chave = lista.map((l) => l.id).join()
  if (chave === useLinhas.getState().chave) return
  useLinhas.setState({
    chave,
    visiveis: new Set(lista.map((l) => l.id)),
    substituidas: new Set(lista.flatMap((l) => (l.substitui ? [l.substitui] : []))),
  })
}
useLinhas.subscribe(recalcular)
useStore.subscribe(recalcular)
useQuiz.subscribe(recalcular)
useMontagem.subscribe(recalcular)
recalcular()

/** A peça 3D antiga some enquanto a linha que a substitui está à vista. */
export const useSubstituida = (id: string) => useLinhas((s) => s.substituidas.has(id))

// ---------------------------------------------------------------- estado do fluxo

const fiosPorCircuito = new Map<string, Fio[]>()
for (const f of chicote.fios as Fio[]) fiosPorCircuito.set(f.circuito, [...(fiosPorCircuito.get(f.circuito) ?? []), f])

/** O estado que os modos já existentes guardam, na forma que fluxoDaLinha lê. */
export function lerEstadoFluxo(): EstadoFluxo {
  const motor = useMotor.getState()
  const aux = estadoAux()
  const freios = useFreios.getState()
  const p = estadoDosFreios(freios.controle, freios.falha).pressao
  const modo = useCircuitos.getState()
  return {
    ...ESTADO_PARADO,
    freio: { dianteiro: p.dianteiro, traseiro: p.traseiro, maxima: PRESSAO_MAXIMA, falha: freios.falha },
    girando: motor.girando,
    rpm: aux.rpm,
    rpmMax: RPM_MAX * 15,
    temperatura: simulacao.temperatura,
    compressor: useLinhas.getState().compressor,
    volante: useChassi.getState().volante / VOLANTE_MAX,
    acelerador: useAuxiliares.getState().acelerador,
    afogador: useAuxiliares.getState().afogador,
    embreagem: useTransmissao.getState().pedal,
    circuito: modo.aberto ? modo.circuito : null,
    energizado: modo.aberto && !!modo.circuito && (fiosPorCircuito.get(modo.circuito) ?? []).some((f) => energizado(f, modo.estado)),
  }
}

/** Anda a temperatura estimada (a cada quadro). */
export function andarTemperatura(dt: number) {
  const { girando, rpm } = useMotor.getState()
  simulacao.temperatura = passoTemperatura(simulacao.temperatura, Math.min(dt, 0.1) * 12, girando, Math.min(1, rpm / RPM_MAX))
}
