/**
 * Auxiliares do motor por dentro: funções puras do carburador, do distribuidor, do alternador e do motor
 * de partida, as poses das peças móveis e a vista explodida dos quatro conjuntos. Cotas de
 * data/auxiliares.json (as mesmas do CAD em pecas_cad/). O ângulo e a rotação do motor são os de
 * src/motor.ts / useMotor: aqui só se deriva deles. Comprimentos em mm; as poses saem em metros, no
 * referencial do carro. Avanço da ignição e tensão de carga são estimativa didática.
 */
import { Matrix4, Vector3 } from 'three'
import cfgJson from '../data/auxiliares.json'
import { CILINDROS, faseDe } from './motor'

export const CFG = cfgJson
const CARB = CFG.carburador
const DIST = CFG.distribuidor
const ALT = CFG.alternador
const PART = CFG.partida
const ELE = CFG.eletrica
const MM = 1 / 1000
const RAD = Math.PI / 180

const limitar = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v))
const modulo = (v: number, m: number) => ((v % m) + m) % m
/** Interpolação linear numa tabela [x, y] crescente em x (fora dela, o valor da ponta). */
function tabela(t: number[][], x: number): number {
  if (x <= t[0][0]) return t[0][1]
  for (let i = 1; i < t.length; i++) {
    const [[x0, y0], [x1, y1]] = [t[i - 1], t[i]]
    if (x <= x1) return y0 + ((y1 - y0) * (x - x0)) / (x1 - x0)
  }
  return t[t.length - 1][1]
}

/** Rotação equivalente de um motor real (rpm) para a de demonstração; 0 com o motor parado. */
export const rpmEquivalente = (rpmDemo: number, girando: boolean) => (girando ? rpmDemo * CFG.escala_rpm : 0)

// ---------------------------------------------------------------- carburador

export const LIMIAR_2 = CARB.borboleta.limiar_2

/** Abertura (graus) das borboletas para o acelerador de 0 a 1: a do 2º só depois do limiar. */
export function borboletas(acelerador: number): [number, number] {
  const a = limitar(acelerador, 0, 1)
  const [m1, m2] = CARB.borboleta.angulo_max_graus
  return [a * m1, (limitar(a - LIMIAR_2, 0, 1) / (1 - LIMIAR_2)) * m2]
}

/** Abertura (graus) da borboleta do afogador: puxado (1) fica fechada. */
export const anguloAfogador = (puxado: number) => (1 - limitar(puxado, 0, 1)) * CARB.afogador.abertura_graus

/** Consumo relativo da cuba (0–1): nada com o motor parado; cresce com a abertura e a rotação. */
export const consumo = (acelerador: number, rpm: number) =>
  rpm <= 0 ? 0 : limitar(0.15 + 0.85 * limitar(acelerador, 0, 1) * Math.min(1, rpm / 3000), 0, 1)

/** Queda (graus) da boia e curso (mm) de abertura da agulha, que acompanha a lingueta. */
export function boiaEAgulha(c: number): { queda: number; agulha: number } {
  const queda = limitar(c, 0, 1) * CARB.boia.queda_max_graus
  return { queda, agulha: (CARB.boia.x_agulha - CARB.boia.pivo[0]) * Math.sin(queda * RAD) }
}

export type Bomba = { anterior: number; recente: number; jato: number }
export const BOMBA_PARADA: Bomba = { anterior: 0, recente: 0, jato: 0 }

/** Bomba de aceleração: só uma abertura rápida (muito curso em pouco tempo) solta o jato. */
export function passoBomba(b: Bomba, acelerador: number, dt: number): Bomba {
  const subida = Math.max(0, acelerador - b.anterior)
  let recente = b.recente * Math.exp(-dt / CARB.bomba.memoria_s) + subida
  let jato = Math.max(0, b.jato - dt / CARB.bomba.duracao_jato_s)
  if (recente > CARB.bomba.disparo) {
    jato = 1
    recente = 0
  }
  return { anterior: acelerador, recente, jato }
}

// ---------------------------------------------------------------- ignição

const AV = DIST.avanco
const CAME = DIST.came
/** Graus de virabrequim entre duas faíscas. */
const ENTRE_FAISCAS = 720 / CILINDROS.length

export const avancoCentrifugo = (rpm: number) => (rpm <= 0 ? 0 : tabela(AV.centrifugo, rpm))

/** Avanço a vácuo (graus): nada na lenta e a pleno; máximo em carga parcial. */
export function avancoVacuo(acelerador: number, rpm: number): number {
  if (rpm <= 0) return 0
  const [a, b, c, d] = AV.vacuo_borboleta
  return tabela([[a, 0], [b, AV.vacuo_max], [c, AV.vacuo_max], [d, 0]], acelerador)
}

export type Avanco = { inicial: number; centrifugo: number; vacuo: number; total: number }
export function avanco(acelerador: number, rpm: number): Avanco {
  const centrifugo = avancoCentrifugo(rpm)
  const vacuo = avancoVacuo(acelerador, rpm)
  return { inicial: AV.inicial, centrifugo, vacuo, total: AV.inicial + centrifugo + vacuo }
}

/** Giro (graus) da árvore do distribuidor: metade do virabrequim. */
export const anguloEixoDistribuidor = (virabrequim: number) => virabrequim / 2

/** Ângulo no plano horizontal (graus, de +x para +z) para onde o rotor aponta. */
export function anguloRotor(virabrequim: number, centrifugo = 0): number {
  return DIST.torres_graus['1'] - (anguloEixoDistribuidor(virabrequim) + centrifugo / 2)
}

/** Cilindro cuja torre está mais perto da ponta do rotor. */
export function cilindroDoRotor(virabrequim: number, centrifugo = 0): number {
  const a = anguloRotor(virabrequim, centrifugo)
  const dist = (cil: number) => Math.abs(modulo(a - DIST.torres_graus[String(cil) as '1'] + 180, 360) - 180)
  return CILINDROS.reduce((m, c) => (dist(c) < dist(m) ? c : m))
}

/** Quanto (mm) o came empurra o platinado; o ressalto começa `total` graus antes de cada PMS. */
export function levantePlatinado(virabrequim: number, total: number): number {
  const x = modulo(virabrequim + total, ENTRE_FAISCAS) / (2 * CAME.abertura_graus)
  return x < 1 ? CAME.levante * Math.sin(Math.PI * x) : 0
}
/** O primário está interrompido (contatos separados). */
export const platinadoAberto = (virabrequim: number, total: number) => levantePlatinado(virabrequim, total) > 0.05

/** PMS de explosão de cada cilindro, reexportado para o painel. */
export { faseDe }

/** Abertura (graus) dos contrapesos para o avanço centrífugo. */
export const aberturaContrapeso = (centrifugo: number) =>
  (DIST.contrapeso.abertura_max_graus * centrifugo) / AV.centrifugo[AV.centrifugo.length - 1][1]

// ---------------------------------------------------------------- carga

/** Rotação do alternador pela correia. */
export const rpmAlternador = (rpmMotor: number) => rpmMotor * ALT.relacao_correia

export function tensaoCarga(rpmMotor: number, partindo: boolean): number {
  if (partindo) return ELE.partida_v
  const [a, b] = ELE.rpm_alternador
  return tabela([[a, ELE.bateria_v], [b, ELE.regulada_v]], rpmAlternador(rpmMotor))
}

// ---------------------------------------------------------------- partida

const T = PART.tempos_s
export const DURACAO_PARTIDA = T.engate + T.giro + T.recuo

export type FasePartida = 'engate' | 'giro' | 'recuo' | 'fim'
export type Partida = {
  fase: FasePartida
  /** 0 solto, 1 puxado */
  solenoide: number
  /** o motor de arranque está girando o volante */
  girandoVolante: boolean
  /** o motor pegou e segue sozinho */
  pegou: boolean
}

/** O que a partida faz `t` segundos depois do botão. */
export function estadoPartida(t: number): Partida {
  if (t < T.engate) return { fase: 'engate', solenoide: limitar(t / T.engate, 0, 1), girandoVolante: false, pegou: false }
  if (t < T.engate + T.giro) return { fase: 'giro', solenoide: 1, girandoVolante: true, pegou: false }
  if (t < DURACAO_PARTIDA)
    return { fase: 'recuo', solenoide: 1 - (t - T.engate - T.giro) / T.recuo, girandoVolante: false, pegou: true }
  return { fase: 'fim', solenoide: 0, girandoVolante: false, pegou: true }
}

const GARFO = PART.garfo
const PINO = [GARFO.pino_bendix[0] - GARFO.pivo[0], GARFO.pino_bendix[1] - GARFO.pivo[1]]
/** Giro (rad, em z) do garfo para o solenoide de 0 a 1. */
export const anguloGarfo = (solenoide: number) => -limitar(solenoide, 0, 1) * GARFO.giro_graus * RAD
/** Curso (mm, para trás) do Bendix: sai do garfo, que sai do solenoide. */
export const cursoBendix = (solenoide: number) => PART.pinhao.curso * limitar(solenoide, 0, 1)

/** Trecho em x (carro) ocupado pelo pinhão. */
export function pinhaoEmX(solenoide: number): [number, number] {
  const [a, b] = PART.pinhao.x
  const d = PART.pos[0] - cursoBendix(solenoide)
  return [a + d, b + d]
}
/** Quanto (mm) da largura do pinhão está dentro da cremalheira. */
export function engrenamento(solenoide: number): number {
  const [a, b] = pinhaoEmX(solenoide)
  const [c, d] = PART.cremalheira.x
  return Math.max(0, Math.min(b, d) - Math.max(a, c))
}
export const bendixEngrenado = (solenoide: number) => engrenamento(solenoide) > 0.5 * (PART.pinhao.x[1] - PART.pinhao.x[0])

const CR = PART.cremalheira
export const RELACAO_PARTIDA = CR.dentes / PART.pinhao.dentes
/** Fase do pinhão (rad) que põe um dente dele num vão da cremalheira. */
export const FASE_PINHAO = (() => {
  const psi = Math.atan2(PART.pos[2] - CR.centro[1], PART.pos[1] - CR.centro[0])
  const passo = (2 * Math.PI) / CR.dentes
  const vao = CR.vao0_graus * RAD + Math.round((psi - CR.vao0_graus * RAD) / passo) * passo
  return psi + Math.PI - (vao - psi) * RELACAO_PARTIDA
})()
/** Giro (rad, em x) do pinhão engrenado no ângulo do virabrequim: contrário ao do volante. */
export const giroPinhao = (virabrequim: number) => FASE_PINHAO + virabrequim * RAD * RELACAO_PARTIDA

// ---------------------------------------------------------------- poses

export type EstadoAux = {
  virabrequim: number
  /** rotação equivalente do motor (0 parado) */
  rpm: number
  acelerador: number
  afogador: number
  /** 0–1 */
  jato: number
  solenoide: number
  /** ângulo (rad) do induzido: segue o pinhão enquanto o arranque gira o volante */
  induzido: number
  pinhao: number
}
export const AUX_REPOUSO: EstadoAux = {
  virabrequim: 0, rpm: 0, acelerador: 0, afogador: 0, jato: 0, solenoide: 0, induzido: 0, pinhao: FASE_PINHAO,
}

type V3 = [number, number, number]
const mover = (x: number, y: number, z: number) => new Matrix4().makeTranslation(x * MM, y * MM, z * MM)
const X = new Vector3(1, 0, 0)
const Y = new Vector3(0, 1, 0)
const Z = new Vector3(0, 0, 1)
/** Giro `a` em torno da reta que passa por `p` (mm) na direção `eixo`. */
const giroEm = (p: V3, eixo: Vector3, a: number) =>
  mover(...p).multiply(new Matrix4().makeRotationAxis(eixo, a)).multiply(mover(-p[0], -p[1], -p[2]))
const em = (pos: number[], x = 0, y = 0, z = 0): V3 => [pos[0] + x, pos[1] + y, pos[2] + z]

/** Leva o trecho a→b (mm, no plano horizontal) ao trecho a1→b1: gira e estica ao longo dele. */
function esticar(a: Vector3, b: Vector3, a1: Vector3, b1: Vector3): Matrix4 {
  const d = b.clone().sub(a)
  const d1 = b1.clone().sub(a1)
  const ang = (v: Vector3) => Math.atan2(-v.z, v.x)
  return mover(a1.x, a1.y, a1.z)
    .multiply(new Matrix4().makeRotationAxis(Y, ang(d1)))
    .multiply(new Matrix4().makeScale(d1.length() / d.length(), 1, 1))
    .multiply(new Matrix4().makeRotationAxis(Y, -ang(d)))
    .multiply(mover(-a.x, -a.y, -a.z))
}

function posesCarburador(e: EstadoAux, m: Map<string, Matrix4>) {
  const P = CARB.pos
  const [x1, x2] = CARB.x_estagio
  const [b1, b2] = borboletas(e.acelerador)
  const eixo = (x: number, graus: number) => giroEm(em(P, x, CARB.borboleta.y, CARB.z), Z, -graus * RAD)
  m.set('carb_borboleta_1', eixo(x1, b1))
  m.set('carb_eixo_acel', eixo(x1, b1))
  m.set('carb_borboleta_2', eixo(x2, b2))
  const af = CARB.afogador
  m.set('carb_afogador', giroEm(em(P, af.x, af.y, CARB.z), Z, anguloAfogador(e.afogador) * RAD))
  const { queda, agulha } = boiaEAgulha(consumo(e.acelerador, e.rpm))
  m.set('carb_boia', giroEm(em(P, CARB.boia.pivo[0], CARB.boia.pivo[1], CARB.z), Z, -queda * RAD))
  m.set('carb_agulha', mover(0, -agulha, 0))
  m.set('carb_bomba', mover(-CARB.bomba.curso * limitar(e.acelerador, 0, 1), 0, 0))
}

function posesDistribuidor(e: EstadoAux, m: Map<string, Matrix4>) {
  const P = DIST.pos as V3
  const av = avanco(e.acelerador, e.rpm)
  const eixo = anguloEixoDistribuidor(e.virabrequim) * RAD
  const arvore = giroEm(P, Y, eixo)
  for (const id of ['dist_eixo', 'dist_engrenagem']) m.set(id, arvore)
  const came = giroEm(P, Y, eixo + (av.centrifugo / 2) * RAD)
  for (const id of ['dist_came', 'dist_rotor']) m.set(id, came)

  const cp = DIST.contrapeso
  const abre = aberturaContrapeso(av.centrifugo) * RAD
  for (const [n, s] of [[1, 1], [2, -1]] as const) {
    const pivo = em(P, s * cp.pivo_r, 0, 0)
    const peso = giroEm(pivo, Y, abre)
    m.set(`dist_contrapeso_${n}`, arvore.clone().multiply(peso))
    const fixa = new Vector3(...em(P, s * cp.mola_fixa[0], cp.mola_y, s * cp.mola_fixa[1]))
    const solta = new Vector3(...em(P, s * cp.mola_movel[0], cp.mola_y, s * cp.mola_movel[1]))
    const levada = solta.clone().multiplyScalar(MM).applyMatrix4(peso).multiplyScalar(1 / MM)
    m.set(`dist_mola_${n}`, arvore.clone().multiply(esticar(fixa, solta, fixa, levada)))
  }

  // o prato gira com o avanço inicial (regulagem) mais o do vácuo, contra o came
  const delta = ((av.inicial + av.vacuo) / 2) * RAD
  const prato = giroEm(P, Y, -delta)
  for (const id of ['dist_prato', 'dist_contato', 'dist_condensador']) m.set(id, prato)
  const [px, pz] = DIST.platinado.pivo
  const abertura = levantePlatinado(e.virabrequim, av.total) / DIST.platinado.braco_seguidor
  m.set('dist_platinado', prato.clone().multiply(giroEm(em(P, px, 0, pz), Y, -abertura)))
  m.set('dist_haste_vacuo', mover(DIST.vacuo.pino_r * Math.sin(delta), 0, DIST.vacuo.pino_r * (1 - Math.cos(delta))))
}

function posesAlternador(e: EstadoAux, m: Map<string, Matrix4>) {
  const giro = giroEm(ALT.pos as V3, X, -e.virabrequim * RAD * ALT.relacao_correia)
  for (const id of ['alt_rotor', 'alt_ventilador', 'alt_polia']) m.set(id, giro)
}

function posesPartida(e: EstadoAux, m: Map<string, Matrix4>) {
  const P = PART.pos as V3
  const s = limitar(e.solenoide, 0, 1)
  const curso = mover(-cursoBendix(s), 0, 0)
  m.set('partida_pinhao', curso.clone().multiply(giroEm(P, X, e.pinhao)))
  m.set('partida_bendix', curso.clone().multiply(giroEm(P, X, e.induzido)))
  m.set('partida_induzido', giroEm(P, X, e.induzido))
  m.set('partida_garfo', giroEm(em(P, GARFO.pivo[0], GARFO.pivo[1], 0), Z, anguloGarfo(s)))
  m.set('partida_nucleo', mover(PART.curso_nucleo * s, 0, 0))
}

/** Pose de cada peça dos auxiliares que se mexe (as outras ficam onde estão). */
export function posesAuxiliares(e: EstadoAux): Map<string, Matrix4> {
  const m = new Map<string, Matrix4>()
  posesCarburador(e, m)
  posesDistribuidor(e, m)
  posesAlternador(e, m)
  posesPartida(e, m)
  return m
}

// ---------------------------------------------------------------- vista explodida e abas

export type ConjuntoAux = 'aux_carburador' | 'aux_distribuidor' | 'aux_alternador' | 'aux_partida'
export const CONJUNTOS_AUXILIARES: ConjuntoAux[] = ['aux_carburador', 'aux_distribuidor', 'aux_alternador', 'aux_partida']
export const ehAux = (c: string | null): c is ConjuntoAux => !!c && (CONJUNTOS_AUXILIARES as string[]).includes(c)

export type Aba = keyof typeof CFG.abas
export const ABAS = Object.keys(CFG.abas) as Aba[]
export const abaDoConjunto = (c: ConjuntoAux) => CFG.conjuntos[c].aba as Aba

type Desloc = Record<string, [number, number, number]>
export type DadosConjunto = { nome: string; eixo: string; casca: string[]; deslocamento: Desloc }
/** O conjunto sai inteiro do cofre (`base`) e as peças se abrem em volta dele. */
export const CONJUNTOS_AUX = Object.fromEntries(
  CONJUNTOS_AUXILIARES.map((c) => {
    const { nome, eixo, casca, base, deslocamento } = CFG.conjuntos[c]
    const d: Desloc = Object.fromEntries(
      Object.entries(deslocamento as Record<string, number[]>).map(([id, v]) => [id, [base[0] + v[0], base[1] + v[1], base[2] + v[2]]]),
    )
    return [c, { nome, eixo, casca, deslocamento: d }]
  }),
) as Record<ConjuntoAux, DadosConjunto>

export const idsDoConjunto = (c: ConjuntoAux) => Object.keys(CONJUNTOS_AUX[c].deslocamento)
/** O que o modo Funcionamento isola em cada aba. */
export const idsDaAba = (a: Aba): string[] => [...CFG.abas[a].conjuntos.flatMap((c) => idsDoConjunto(c as ConjuntoAux)), ...CFG.abas[a].extras]
export const cascasDaAba = (a: Aba): string[] => CFG.abas[a].conjuntos.flatMap((c) => CONJUNTOS_AUX[c as ConjuntoAux].casca)
export const IDS_AUXILIARES: string[] = CONJUNTOS_AUXILIARES.flatMap(idsDoConjunto)

export const rotuloAux = (id: string): string | undefined => (CFG.rotulos as Record<string, string>)[id]
