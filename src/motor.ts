/**
 * Cinemática do motor 250: funções puras do ângulo do virabrequim. Comprimentos em mm no referencial
 * do carro (x frente, y cima, z direita); ângulos do virabrequim em graus, com 0 no PMS de explosão
 * do cilindro 1 (um ciclo = 720°). Visto da frente o motor gira no sentido horário: rotação negativa
 * em x. As cotas vêm de parts.json, as mesmas das peças em pecas_cad.
 */
import { pecas, rawVeiculo, type Instancia, type Peca } from './data'

const M = rawVeiculo.motor
export const CILINDROS = [1, 2, 3, 4, 5, 6]
export const CICLO = 720
export const RAIO_MANIVELA = M.curso_mm / 2
export const BIELA = M.biela_mm
export const ORDEM_IGNICAO = M.ignicao.split('-').map(Number)
export const LEVANTE_VALVULA = M.levante_valvula_mm
const ABERTURA = { adm: M.abertura_adm_graus, esc: M.abertura_esc_graus }
const RAD = Math.PI / 180

const posDe = (id: string) => pecas.find((p) => p.id === id)!.geo.pos
const EIXO_Y = posDe('virabrequim')[1]
const COMANDO: [number, number] = [EIXO_Y + M.comando_eixo_mm[0], M.comando_eixo_mm[1]] // (y, z)
const BRACO_VARETA = M.vareta_z_mm - M.balancim_pivo_z_mm
export const RAZAO_BALANCIM = M.balancim_pivo_z_mm / BRACO_VARETA
const COMPRIMENTO = Math.hypot(M.valvula_topo_y_mm - COMANDO[0], M.vareta_z_mm - COMANDO[1])
/** (y, z) unitário do eixo dos tuchos e das varetas. */
export const EIXO_TUCHO: [number, number] = [
  (M.valvula_topo_y_mm - COMANDO[0]) / COMPRIMENTO,
  (M.vareta_z_mm - COMANDO[1]) / COMPRIMENTO,
]

const modulo = (v: number, m: number) => ((v % m) + m) % m

/** Ângulo (0–720) em que o cilindro explode, pela ordem de ignição. */
export const faseDe = (cil: number) => (ORDEM_IGNICAO.indexOf(cil) * CICLO) / ORDEM_IGNICAO.length

/** Posição do cilindro no próprio ciclo: graus desde o PMS de explosão dele, 0–720. */
export const faseCilindro = (angulo: number, cil: number) => modulo(angulo - faseDe(cil), CICLO)

export type Tempo = 'explosão' | 'escape' | 'admissão' | 'compressão'
const TEMPOS: Tempo[] = ['explosão', 'escape', 'admissão', 'compressão']

/** Um dos quatro tempos (180° cada), a partir do PMS de explosão. */
export const tempoCilindro = (angulo: number, cil: number): Tempo =>
  TEMPOS[Math.floor(faseCilindro(angulo, cil) / 180)]

/** Graus depois do PMS em que a faísca fica acesa no indicador e na vela. */
export const DURACAO_FAISCA = 40
export const faiscando = (angulo: number, cil: number) => faseCilindro(angulo, cil) < DURACAO_FAISCA

/** Acende no 3D os clarões (um por vela) dos mesmos cilindros que o painel marca, girando ou parado. */
export function acenderClaroes(claroes: ({ visible: boolean } | null)[], velas: { cil: number }[], angulo: number) {
  velas.forEach((v, k) => {
    const c = claroes[k]
    if (c) c.visible = faiscando(angulo, v.cil)
  })
}

type CenaDoClarao = {
  raioX: boolean
  corteAtivo: boolean
  explodir: number
  /** o sistema das velas está ligado */
  velasVisiveis: boolean
  /** o sistema do monobloco está ligado */
  carroceriaVisivel: boolean
  /** o capô da lataria própria está aberto */
  capoAberto?: boolean
}

/** O clarão só aparece quando dá para olhar dentro do carro: raio-X, corte, carroceria escondida ou capô aberto. */
export const mostrarClaroes = (c: CenaDoClarao) =>
  c.velasVisiveis && c.explodir === 0 && (c.raioX || c.corteAtivo || !c.carroceriaVisivel || !!c.capoAberto)

/** Altura (mm) do pino do pistão acima do eixo do virabrequim: biela-manivela exata. */
export function alturaPino(alfa: number): number {
  const a = alfa * RAD
  return RAIO_MANIVELA * Math.cos(a) + Math.sqrt(BIELA ** 2 - (RAIO_MANIVELA * Math.sin(a)) ** 2)
}

/** Centro do moente (y acima do eixo, z) do cilindro na fase `alfa`. */
export const moente = (alfa: number): [number, number] => [
  RAIO_MANIVELA * Math.cos(alfa * RAD),
  -RAIO_MANIVELA * Math.sin(alfa * RAD),
]

/** Inclinação (rad, em torno de x) da biela na fase `alfa`. */
export const inclinacaoBiela = (alfa: number) => Math.asin((RAIO_MANIVELA * Math.sin(alfa * RAD)) / BIELA)

/** Abertura (mm) da válvula na fase `alfa` do cilindro. */
export function levanteValvula(alfa: number, tipo: 'adm' | 'esc'): number {
  const [abre, fecha] = ABERTURA[tipo]
  const x = (modulo(alfa - (abre + fecha) / 2 + CICLO / 2, CICLO) - CICLO / 2) / ((fecha - abre) / 2)
  return Math.abs(x) < 1 ? LEVANTE_VALVULA * Math.cos((Math.PI * x) / 2) ** 2 : 0
}

/** Teto da válvula reguladora da bomba de óleo (kgf/cm²). */
export const PRESSAO_REGULADA = 2.8

/** Pressão do óleo (kgf/cm², motor quente) estimada pelo RPM: estimativa didática, não é dado de fábrica. */
export const pressaoOleo = (rpm: number) => (rpm <= 0 ? 0 : Math.min(PRESSAO_REGULADA, +(0.6 + rpm * 0.0007).toFixed(3)))

/** Movimento rígido no referencial do carro: p' = Rx(rotX)·p + t (t em mm). */
export type Pose = { t: [number, number, number]; rotX: number }

const girarX = (y: number, z: number, a: number): [number, number] => [
  y * Math.cos(a) - z * Math.sin(a),
  y * Math.sin(a) + z * Math.cos(a),
]

/** Leva o ponto `de` (y, z) até `para`, girando `a` em torno dele. */
function poseEmTorno(de: [number, number], para: [number, number], a: number): Pose {
  const [y, z] = girarX(de[0], de[1], a)
  return { t: [0, para[0] - y, para[1] - z], rotX: a }
}

const girando = (eixo: [number, number], a: number) => poseEmTorno(eixo, eixo, a)

const SOLIDARIAS_AO_VIRABREQUIM = new Set(['virabrequim', 'polia_virabrequim', 'volante_motor', 'engrenagem_virabrequim'])
const SOLIDARIAS_AO_COMANDO = new Set(['arvore_comando', 'engrenagem_comando'])

/**
 * Movimento de uma peça inteira desde a pose do modelo (virabrequim em 0). undefined = parada
 * (inclusive as peças com instâncias, que se movem cópia a cópia).
 */
export function posePeca(id: string, angulo: number): Pose | undefined {
  if (SOLIDARIAS_AO_VIRABREQUIM.has(id)) return girando([EIXO_Y, 0], -angulo * RAD)
  // meia volta do comando por volta do virabrequim, no sentido contrário
  if (SOLIDARIAS_AO_COMANDO.has(id)) return girando(COMANDO, (angulo / 2) * RAD)
  const m = /^(pistao|biela)_([1-6])$/.exec(id)
  if (!m) return undefined
  const cil = Number(m[2])
  const alfa = faseCilindro(angulo, cil)
  const parado = faseCilindro(0, cil)
  if (m[1] === 'pistao') return { t: [0, alturaPino(alfa) - alturaPino(parado), 0], rotX: 0 }
  const [y0, z0] = moente(parado)
  const [y1, z1] = moente(alfa)
  return poseEmTorno([EIXO_Y + y0, z0], [EIXO_Y + y1, z1], inclinacaoBiela(alfa) - inclinacaoBiela(parado))
}

/** Movimento de uma cópia em torno da própria origem: deslocamento (mm), giro em x e escala em y. */
export type PoseInstancia = { desloc: [number, number, number]; rotX: number; escalaY: number }

const REPOUSO: PoseInstancia = { desloc: [0, 0, 0], rotX: 0, escalaY: 1 }

export function poseInstancia(id: string, inst: Instancia, angulo: number): PoseInstancia {
  if (inst.valvula === 'vela') return REPOUSO
  const v = levanteValvula(faseCilindro(angulo, inst.cil), inst.valvula)
  const noRessalto = v / RAZAO_BALANCIM
  switch (id) {
    case 'valvulas_adm':
    case 'valvulas_esc':
      return { ...REPOUSO, desloc: [0, -v, 0] }
    case 'molas_valvulas':
      return { ...REPOUSO, escalaY: (M.mola_altura_mm - v) / M.mola_altura_mm }
    case 'balancins':
      // a ponta da vareta sobe, a da válvula desce
      return { ...REPOUSO, rotX: -Math.asin(noRessalto / BRACO_VARETA) }
    case 'tuchos':
    case 'varetas':
      return { ...REPOUSO, desloc: [0, EIXO_TUCHO[0] * noRessalto, EIXO_TUCHO[1] * noRessalto] }
    default:
      return REPOUSO
  }
}

const MOVEIS = new Set(['molas_valvulas', 'balancins', 'tuchos', 'varetas', 'valvulas_adm', 'valvulas_esc'])
/** Peças internas da transmissão (segundo arquivo): giram ou deslizam dentro das carcaças. */
const INTERNAS_TRANSMISSAO =
  /^(disco_pressao|disco_embreagem|diafragma_embreagem|rolamento_encosto|eixo_(piloto|principal|satelites)|engrenagem_(1a|2a|3a|re|intermediaria_re)|trem_secundario|sincronizador_(12|34)|haste_(12|34|re)|setor_(12|34)|pinhao_diferencial|satelite_dif_[ab]|planetaria_[ed]|rolamento_(dif_[ed]|pinhao))$/

/** Peças internas do motor que se movem: o corte pode poupá-las para mostrá-las inteiras. */
export const ehMovelInterna = (p: Pick<Peca, 'id'>) =>
  MOVEIS.has(p.id) || SOLIDARIAS_AO_COMANDO.has(p.id) || /^(virabrequim|engrenagem_virabrequim|(pistao|biela)_[1-6])$/.test(p.id)

/** Móveis internas do motor e da transmissão: o corte pode poupá-las para mostrá-las inteiras. */
export const poupadaPeloCorte = (p: Pick<Peca, 'id'>) =>
  ehMovelInterna(p) || /^(bomba_oleo|pratos_mola_valvula|travas_valvula)$/.test(p.id) || INTERNAS_TRANSMISSAO.test(p.id)
