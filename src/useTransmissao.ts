/** Estado da transmissão por dentro (pedal, alavanca, vista explodida) e a aplicação das poses no 3D. */
import { useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Matrix4, type Group } from 'three'
import { create } from 'zustand'
import { useBrilho } from './useBrilho'
import { quadroDoChassi, useChassi } from './useChassi'
import { useMotor } from './useMotor'
import { useStore } from './store'
import { CICLO } from './motor'
import {
  CONJUNTOS,
  DENTES_DIF,
  FASE_ZERO,
  POSICOES_H,
  angulosCambio,
  curvaDoVolante,
  embreagemAcionada,
  limitar,
  limitarH,
  marchaDaPosicao,
  acoplamento,
  passoSaida,
  posesTransmissao,
  tentarEngatar,
  type Conjunto,
  type Fase,
  type Marcha,
  type PosicaoH,
} from './transmissao'
import { posesMecanica20 } from './poses_mecanica20'
import { CASCAS_FREIOS, IDS_FREIOS, ehFreio, estadoDosFreios, posesFreios } from './freios'
import { destacarFluido, useFreios } from './useFreios'
import { abaDoConjunto, cascasDaAba, ehAux, idsDaAba, posesAuxiliares, CFG as AUX, type Aba, type ConjuntoAux } from './auxiliares'
import { estadoAux, useAuxiliares } from './useAuxiliares'

const RAD = Math.PI / 180
const VEL_ALAVANCA = 6 // unidades do padrão em H por segundo
export const OPACIDADE_CASCA = 0.2
const DURACAO_DESMONTAGEM = 1.2 // s
/** A carroceria sai em quatro etapas, uma depois da outra. */
const DURACAO_CARROCERIA = 4.4 // s

type Estado = {
  /** conjunto cujo painel Funcionamento está aberto */
  funcionamento: Conjunto | null
  /** conjunto em vista explodida (ou voltando) */
  desmontado: Conjunto | null
  /** 0 montado, 1 aberto; anima até `desmontando` */
  desmontagem: number
  desmontando: boolean
  /** a câmera já foi levada ao conjunto aberto */
  enquadrado: boolean
  pedal: number
  alavanca: PosicaoH
  /** marcha pedida pelos botões; a alavanca anda até lá */
  alvo: Marcha | null
  aviso: string | null
  /** mostra o interior: a carcaça esmaece */
  interior: boolean
  /** diferencial: gira o cardã sozinho, sem o câmbio */
  cardanGira: boolean
  rpmCardan: number
  setPedal: (v: number) => void
  pedirMarcha: (m: Marcha) => void
  arrastarAlavanca: (alvo: PosicaoH) => void
  setInterior: (v: boolean) => void
  setCardan: (gira: boolean, rpm?: number) => void
  abrirFuncionamento: (c: Conjunto, primeiro?: string) => void
  /** troca a sub-aba do modo Auxiliares */
  abrirAba: (a: Aba) => void
  fecharFuncionamento: () => void
  desmontar: (c: Conjunto, primeiro?: string) => void
  montar: () => void
}

let idAviso = 0
const idsDo = (c: Conjunto, primeiro?: string) => {
  const ids = Object.keys(CONJUNTOS[c].deslocamento)
  return primeiro && ids.includes(primeiro) ? [primeiro, ...ids.filter((i) => i !== primeiro)] : ids
}
/** Isola o conjunto (o resto do carro esmaece) e pede o enquadramento. */
function isolarConjunto(c: Conjunto, primeiro?: string) {
  isolarIds(idsDo(c, primeiro))
}
function isolarAba(a: Aba, primeiro?: string) {
  const ids = idsDaAba(a)
  isolarIds(primeiro && ids.includes(primeiro) ? [primeiro, ...ids.filter((i) => i !== primeiro)] : ids)
}
function isolarIds(ids: string[]) {
  useStore.setState({ isolado: ids })
  useStore.getState().verNo3D(ids)
}

export const useTransmissao = create<Estado>((set, get) => ({
  funcionamento: null,
  desmontado: null,
  desmontagem: 0,
  desmontando: false,
  enquadrado: false,
  pedal: 0,
  alavanca: POSICOES_H.N,
  alvo: null,
  aviso: null,
  interior: true,
  cardanGira: false,
  rpmCardan: 60,
  setPedal: (v) => set({ pedal: limitar(v, 0, 1) }),
  pedirMarcha: (m) => {
    const { ok, aviso } = tentarEngatar(m, get().pedal)
    if (!ok) return avisar(aviso!)
    set({ alvo: m, aviso: null })
  },
  arrastarAlavanca: (alvo) => {
    const { alavanca, pedal } = get()
    const nova = limitarH(alavanca, alvo)
    // sair do ponto morto sem pisar na embreagem: a luva raspa e a alavanca não vai
    if (Math.abs(nova.lin) > 0.2 && Math.abs(alavanca.lin) <= 0.2 && !embreagemAcionada(pedal)) {
      avisar(tentarEngatar('1', pedal).aviso!)
      return set({ alavanca: { col: nova.col, lin: Math.sign(nova.lin) * 0.2 }, alvo: null })
    }
    if (Math.abs(nova.lin) > 0.2 && !embreagemAcionada(pedal) && marchaDaPosicao(alavanca) === 'N') {
      avisar(tentarEngatar('1', pedal).aviso!)
      return set({ alavanca: { col: nova.col, lin: Math.sign(nova.lin) * 0.2 }, alvo: null })
    }
    set({ alavanca: nova, alvo: null, aviso: null })
  },
  setInterior: (interior) => set({ interior }),
  setCardan: (cardanGira, rpm) => set((s) => ({ cardanGira, rpmCardan: rpm ?? s.rpmCardan })),
  abrirFuncionamento: (c, primeiro) => {
    set({ funcionamento: c, aviso: null })
    // o modo Freios é um só: isola o sistema inteiro, do pedal às quatro rodas
    if (ehFreio(c)) {
      if (!get().desmontado) isolarIds(primeiro ? [primeiro, ...IDS_FREIOS.filter((i) => i !== primeiro)] : IDS_FREIOS)
    } else if (ehAux(c)) {
      useAuxiliares.getState().setAba(abaDoConjunto(c))
      if (!get().desmontado) isolarAba(abaDoConjunto(c), primeiro)
    } else if (get().desmontado !== c) isolarConjunto(c, primeiro)
  },
  abrirAba: (aba) => {
    useAuxiliares.getState().setAba(aba)
    set({ funcionamento: AUX.abas[aba].conjuntos[0] as ConjuntoAux })
    if (!get().desmontado) isolarAba(aba)
  },
  fecharFuncionamento: () => {
    set({ funcionamento: null, aviso: null, alvo: null, cardanGira: false })
    useFreios.setState({ controle: 0, falha: null })
    useAuxiliares.getState().reiniciar()
    if (!get().desmontado) useStore.getState().mostrarTudo()
  },
  desmontar: (c, primeiro) => {
    set({ desmontado: c, desmontando: true, enquadrado: false })
    useStore.setState({ isolado: idsDo(c, primeiro) })
  },
  montar: () => set({ desmontando: false }),
}))

function avisar(texto: string) {
  const id = ++idAviso
  useTransmissao.setState({ aviso: texto })
  setTimeout(() => idAviso === id && useTransmissao.setState({ aviso: null }), 4000)
}

/** Ids das cascas que esmaecem agora (carcaça do conjunto aberto ou com o interior ligado). */
export function cascasAtivas(): readonly string[] {
  const { desmontado, desmontagem, funcionamento, interior } = useTransmissao.getState()
  const ids: string[] = []
  if (desmontado && desmontagem > 0) ids.push(...CONJUNTOS[desmontado].casca)
  if (funcionamento && interior)
    ids.push(...(ehFreio(funcionamento) ? CASCAS_FREIOS : ehAux(funcionamento) ? cascasDaAba(abaDoConjunto(funcionamento)) : CONJUNTOS[funcionamento].casca))
  return ids
}

// ---------------------------------------------------------------- simulação por quadro

/** Ângulos de cada corpo neste quadro (mutável: muda a cada quadro, fora do store do React). */
export const fase: Fase = { ...FASE_ZERO }
let poses = new Map<string, Matrix4>()
let anguloAntes = 0
let cambioAntes = angulosCambio(0)

export function reiniciarSimulacao() {
  Object.assign(fase, FASE_ZERO)
  anguloAntes = useMotor.getState().angulo
  cambioAntes = angulosCambio(0)
}

/** Menor diferença entre dois ângulos do ciclo (graus). */
const passoCiclo = (agora: number, antes: number) => ((((agora - antes) % CICLO) + CICLO + CICLO / 2) % CICLO) - CICLO / 2

/** Anda a alavanca até a marcha pedida, passando pelo ponto morto. */
function andarAlavanca(a: PosicaoH, alvo: PosicaoH, dt: number): PosicaoH {
  const passo = VEL_ALAVANCA * dt
  const toward = (v: number, t: number) => (v < t ? Math.min(t, v + passo) : Math.max(t, v - passo))
  if (Math.abs(a.col - alvo.col) > 1e-6) {
    // primeiro volta ao ponto morto, depois anda de lado
    if (Math.abs(a.lin) > 1e-6) return { col: a.col, lin: toward(a.lin, 0) }
    return { col: toward(a.col, alvo.col), lin: 0 }
  }
  return { col: a.col, lin: toward(a.lin, alvo.lin) }
}

/** Marcha engatada neste instante. */
export const marchaAtual = (): Marcha => marchaDaPosicao(useTransmissao.getState().alavanca)

function avancar(dt: number) {
  const s = useTransmissao.getState()
  // alavanca
  if (s.alvo) {
    const alvo = POSICOES_H[s.alvo]
    const nova = andarAlavanca(s.alavanca, alvo, dt)
    const chegou = Math.abs(nova.col - alvo.col) < 1e-6 && Math.abs(nova.lin - alvo.lin) < 1e-6
    useTransmissao.setState({ alavanca: nova, ...(chegou ? { alvo: null } : {}) })
  }
  // vista explodida
  const alvoD = s.desmontando ? 1 : 0
  if (s.desmontagem !== alvoD) {
    const passo = dt / (s.desmontado === 'carroceria' ? DURACAO_CARROCERIA : DURACAO_DESMONTAGEM)
    const d = s.desmontagem < alvoD ? Math.min(alvoD, s.desmontagem + passo) : Math.max(alvoD, s.desmontagem - passo)
    useTransmissao.setState({ desmontagem: d })
    if (d === 0 && s.desmontado) {
      useTransmissao.setState({ desmontado: null })
      if (!s.funcionamento) useStore.getState().mostrarTudo()
    }
    if (d === 1 && s.desmontado && !s.enquadrado) {
      useTransmissao.setState({ enquadrado: true })
      useStore.getState().verNo3D(idsDo(s.desmontado, useStore.getState().selecionada ?? undefined))
    }
  }

  // giro: o virabrequim (do motor) passa ao eixo piloto pela embreagem
  const { angulo } = useMotor.getState()
  const dCrank = -passoCiclo(angulo, anguloAntes) * RAD
  anguloAntes = angulo
  fase.crank = -angulo * RAD
  const dEntrada = dCrank * acoplamento(s.pedal)
  fase.entrada += dEntrada
  const marcha = marchaAtual()
  const depois = angulosCambio(fase.entrada)
  const saidaAntes = fase.saida
  fase.saida = passoSaida(fase.saida, marcha, cambioAntes, depois, dEntrada)
  cambioAntes = depois
  // cardã: o da saída do câmbio, ou o que o painel do diferencial gira sozinho
  const dCardan = s.cardanGira ? -s.rpmCardan * 6 * RAD * dt : fase.saida - saidaAntes
  fase.cardan += dCardan
  const dCoroa = (dCardan * DENTES_DIF.pinhao) / DENTES_DIF.coroa
  fase.coroa += dCoroa
  // em curva a roda de dentro gira menos; a média é a coroa
  const { raio, lado } = curvaDoVolante(useChassi.getState().volante)
  const f = Number.isFinite(raio) ? 1410 / 2 / raio : 0
  fase.esq += dCoroa * (1 - lado * f)
  fase.dir += dCoroa * (1 + lado * f)
}

/** Dentro do Canvas, antes das peças: avança a simulação e calcula as poses do quadro. */
export function SimuladorTransmissao() {
  useFrame((_, dt) => {
    useAuxiliares.getState().avancar(Math.min(dt, 0.1))
    avancar(Math.min(dt, 0.1))
    const s = useTransmissao.getState()
    poses = posesTransmissao({
      pedal: s.pedal,
      alavanca: s.alavanca,
      fase,
      desmontagem: s.desmontagem,
      conjunto: s.desmontado,
    })
    const freando = ehFreio(s.funcionamento)
    if (freando) {
      const { controle, falha } = useFreios.getState()
      // a vista explodida (já em `poses`) leva a peça acionada junto
      for (const [id, m] of posesFreios(estadoDosFreios(controle, falha))) poses.set(id, (poses.get(id) ?? new Matrix4()).multiply(m))
    }
    destacarFluido(freando)
    // distribuidor, alternador, arranque e carburador seguem o motor mesmo com o painel fechado
    for (const [id, m] of posesAuxiliares(estadoAux())) poses.set(id, (poses.get(id) ?? new Matrix4()).multiply(m))
    // polias, embreagem do compressor e válvula do termostato (lote 20)
    for (const [id, m] of posesMecanica20()) poses.set(id, (poses.get(id) ?? new Matrix4()).multiply(m))
    // a engrenagem engatada acende enquanto o painel do câmbio está aberto
    destacarEngatada(s.funcionamento === 'cambio' ? marchaAtual() : null)
  }, -1)
  return null
}

const CHAVES_BRILHO = ['engrenagem_1a', 'engrenagem_2a', 'engrenagem_3a', 'engrenagem_re', 'eixo_piloto']
let marchaAcesa: Marcha | null | undefined
function destacarEngatada(m: Marcha | null) {
  if (m === marchaAcesa) return
  marchaAcesa = m
  const alvos = new Map(useBrilho.getState().alvos)
  for (const k of CHAVES_BRILHO) alvos.delete(k)
  const acender = m === '4' ? ['eixo_piloto'] : m === 'R' ? ['engrenagem_re'] : m && m !== 'N' ? [`engrenagem_${m}a`] : []
  for (const k of acender) alvos.set(k, { cor: '#ffb000', forca: 0.85 })
  useBrilho.setState({ alvos })
}

const identidade = new Matrix4()
/** Peças do diferencial acompanham a carcaça quando a suspensão traseira anda. */
const COM_A_CARCACA = new Set(Object.keys(CONJUNTOS.diferencial.deslocamento).filter((i) => i !== 'carcaca_eixo'))
const composta = new Matrix4()

/** Leva o grupo da peça à pose da transmissão (somada à do chassi, se houver); sem pose, devolve ao lugar. */
export function usePoseTransmissao(id: string, grupo: RefObject<Group | null>) {
  const aplicado = useRef<Group | null>(null)
  useFrame(() => {
    const g = grupo.current
    if (!g || id === 'volante_motor') return
    const minha = poses.get(id)
    const porChassi = quadroDoChassi().poses
    const doChassi = porChassi.get(id) ?? (COM_A_CARCACA.has(id) ? porChassi.get('carcaca_eixo') : undefined)
    const m = doChassi ? composta.copy(doChassi).multiply(minha ?? identidade) : minha
    if (m && !m.equals(identidade)) {
      g.matrixAutoUpdate = false
      g.matrix.copy(m)
      g.matrixWorldNeedsUpdate = true
      aplicado.current = g
    } else if (aplicado.current === g) {
      g.matrix.identity()
      g.matrixAutoUpdate = true
      g.matrixWorldNeedsUpdate = true
      aplicado.current = null
    }
  })
}
