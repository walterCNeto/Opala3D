/**
 * Freios por dentro: funções puras da hidráulica (estimativa didática), da cinemática do pedal, da pinça
 * flutuante e do tambor, e a vista explodida dos três conjuntos. Cotas de data/freios.json (as mesmas do
 * CAD em pecas_cad/). Comprimentos em mm; as poses saem em metros, no referencial do carro.
 */
import { Matrix4, Vector3 } from 'three'
import cfgJson from '../data/freios.json'

export const CFG = cfgJson
const H = CFG.hidraulica
const PED = CFG.pedal
const TAM = CFG.tambor
const DIS = CFG.disco
const MM = 1 / 1000

export type Circuito = 'dianteiro' | 'traseiro'
export const CIRCUITOS: Circuito[] = ['dianteiro', 'traseiro']
/** Circuito com vazamento (não pressuriza), ou null com os dois bons. */
export type Falha = Circuito | null

const limitar = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v))
const area = (diametroMm: number) => (Math.PI * (diametroMm * MM) ** 2) / 4

/** Força na haste depois do servo (N), para a força `f` (N) no pé. */
export function forcaNaHaste(f: number): { entrada: number; saida: number } {
  const entrada = Math.max(0, f - H.forca_folga_n) * H.relacao_pedal
  const assistencia = H.servo_vacuo_bar * 1e5 * area(H.servo_diametro_mm)
  // o servo multiplica até o vácuo acabar; daí em diante só soma o que ele já dava
  return { entrada, saida: Math.min(entrada * H.servo_ganho, entrada + assistencia) }
}

/** Pressão no cilindro-mestre (bar) para a força na haste (N). */
export const pressaoMestre = (forcaHaste: number) => forcaHaste / area(H.mestre_diametro_mm) / 1e5

/** Válvula equalizadora: acima do corte, o circuito traseiro sobe mais devagar. */
export const pressaoTraseira = (p: number) => (p <= H.valvula_corte_bar ? p : H.valvula_corte_bar + (p - H.valvula_corte_bar) * H.valvula_razao)

export const PRESSAO_MAXIMA = pressaoMestre(forcaNaHaste(H.forca_max_n).saida)

const RAIO_SAPATA = Math.hypot(TAM.pivo_sapata[0], TAM.pivo_sapata[1])

export type Estado = {
  /** força no pedal (N) */
  forca: number
  forcaServo: number
  pressao: Record<Circuito, number>
  /** curso da haste do servo (mm) */
  curso: number
  anguloPedal: number
  /** curso da sapata do pedal (mm) */
  cursoPedal: number
  pistaoPrimario: number
  pistaoSecundario: number
  /** quanto cada pastilha andou até o disco (mm) */
  avancoPastilha: number
  /** quanto a lona andou até o tambor (mm), o giro de cada sapata e o curso de cada pistão do cilindro */
  avancoLona: number
  anguloSapata: number
  avancoPistaoRoda: number
}

const BRACO_SAPATA = Math.hypot(PED.sapata[0] - PED.pivo[0], PED.sapata[1] - PED.pivo[1])

/** Tudo o que o pedal faz, para a força de 0 a 1 do curso do controle. */
export function estadoDosFreios(controle: number, falha: Falha): Estado {
  const forca = limitar(controle, 0, 1) * H.forca_max_n
  // até a força de folga, o pedal só tira as folgas: quase nenhuma pressão
  const tomada = Math.min(1, forca / H.forca_folga_n)
  const { saida } = forcaNaHaste(forca)
  const p = pressaoMestre(saida)
  const pressao = {
    dianteiro: falha === 'dianteiro' ? 0 : p,
    traseiro: falha === 'traseiro' ? 0 : pressaoTraseira(p),
  }
  const base = H.curso_folga_mm * tomada + (H.curso_elastico_mm * p) / PRESSAO_MAXIMA
  // o pistão do circuito que vaza anda sem resistência até encostar: o pedal desce mais
  const extra = falha ? H.curso_falha_mm * tomada : 0
  const curso = base + extra
  const anguloPedal = Math.asin(curso / PED.braco_haste)
  const secundario = base * H.relacao_secundario + (falha === 'traseiro' ? extra : 0)
  const avancoPastilha = falha === 'dianteiro' ? 0 : DIS.avanco_pastilha * tomada
  const avancoLona = falha === 'traseiro' ? 0 : TAM.avanco_lona * tomada
  const anguloSapata = avancoLona / RAIO_SAPATA
  return {
    forca,
    forcaServo: saida,
    pressao,
    curso,
    anguloPedal,
    cursoPedal: BRACO_SAPATA * Math.sin(anguloPedal),
    pistaoPrimario: curso,
    pistaoSecundario: secundario,
    avancoPastilha,
    avancoLona,
    anguloSapata,
    avancoPistaoRoda: anguloSapata * (TAM.cilindro_v - TAM.pivo_sapata[1]),
  }
}

const mover = (x: number, y: number, z: number) => new Matrix4().makeTranslation(x * MM, y * MM, z * MM)
const Z = new Vector3(0, 0, 1)
const giroZ = (x: number, y: number, a: number) => mover(x, y, 0).multiply(new Matrix4().makeRotationAxis(Z, a)).multiply(mover(-x, -y, 0))
const escalaX = (x: number, k: number) => mover(x, 0, 0).multiply(new Matrix4().makeScale(k, 1, 1)).multiply(mover(-x, 0, 0))

/** Pose de cada peça dos freios que se mexe com o pedal (as outras ficam onde estão). */
export function posesFreios(e: Estado): Map<string, Matrix4> {
  const m = new Map<string, Matrix4>()
  m.set('pedal_freio', giroZ(PED.pivo[0], PED.pivo[1], e.anguloPedal))
  m.set('haste_servo', mover(e.curso, 0, 0))
  m.set('pistao_primario', mover(e.pistaoPrimario, 0, 0))
  m.set('pistao_secundario', mover(e.pistaoSecundario, 0, 0))
  const [cx, cy] = TAM.centro
  const [px, pv] = TAM.pivo_sapata
  const a = e.anguloSapata
  const mola = ({ v, meio_vao }: { v: number; meio_vao: number }) => escalaX(cx, 1 + (a * (v - pv)) / meio_vao)
  for (const l of ['e', 'd']) {
    // para dentro do carro: +z na roda esquerda
    const dentro = l === 'e' ? 1 : -1
    const p = e.avancoPastilha
    // pinça flutuante: o pistão empurra a pastilha de dentro e o corpo desliza para o outro lado
    for (const id of ['pinca', 'sangrador']) m.set(`${id}_${l}`, mover(0, 0, dentro * p))
    for (const id of ['pistao_pinca', 'pastilha_int']) m.set(`${id}_${l}`, mover(0, 0, -dentro * p))
    m.set(`pastilha_ext_${l}`, mover(0, 0, dentro * p))
    // sapatas giram sobre a ponta de baixo, apoiada no regulador
    m.set(`sapata_prim_${l}`, giroZ(cx + px, cy + pv, -a))
    m.set(`sapata_sec_${l}`, giroZ(cx - px, cy + pv, a))
    m.set(`alavanca_estac_${l}`, giroZ(cx - px, cy + pv, a))
    m.set(`pistao_cil_frente_${l}`, mover(e.avancoPistaoRoda, 0, 0))
    m.set(`pistao_cil_tras_${l}`, mover(-e.avancoPistaoRoda, 0, 0))
    m.set(`mola_retorno_sup_${l}`, mola(TAM.mola_sup))
    m.set(`mola_retorno_inf_${l}`, mola(TAM.mola_inf))
  }
  return m
}

// ---------------------------------------------------------------- cor do fluido

const FRIO = [47, 128, 237]
const QUENTE = [255, 48, 32]
/** Cor do fluido numa linha: azul sem pressão, vermelho na máxima; cinza no circuito com vazamento. */
export function corDoFluido(pressao: number, falhou: boolean): string {
  if (falhou) return '#6b6b6b'
  const t = limitar(pressao / PRESSAO_MAXIMA, 0, 1)
  return '#' + FRIO.map((v, i) => Math.round(v + (QUENTE[i] - v) * t).toString(16).padStart(2, '0')).join('')
}

/** Peças que mostram o fluido de cada circuito. */
export function pecasDoFluido(c: Circuito): string[] {
  const pistoes = c === 'dianteiro' ? ['pistao_primario', 'pistao_pinca_e', 'pistao_pinca_d'] : ['pistao_secundario',
    'pistao_cil_frente_e', 'pistao_cil_frente_d', 'pistao_cil_tras_e', 'pistao_cil_tras_d']
  return [...CFG.circuitos[c].linhas, ...pistoes]
}

// ---------------------------------------------------------------- vista explodida

export type ConjuntoFreio = 'freio_diant' | 'freio_tras' | 'freio_comando'
export const CONJUNTOS_DE_FREIO: ConjuntoFreio[] = ['freio_diant', 'freio_tras', 'freio_comando']
export const ehFreio = (c: string | null): c is ConjuntoFreio => !!c && (CONJUNTOS_DE_FREIO as string[]).includes(c)

type Desloc = Record<string, [number, number, number]>
/** Acrescenta o lado direito (z invertido) de cada peça "_e". */
export function espelharDeslocamento(d: Record<string, number[]>): Desloc {
  const out: Desloc = {}
  for (const [id, [x, y, z]] of Object.entries(d)) {
    out[id] = [x, y, z]
    if (id.endsWith('_e')) out[id.slice(0, -2) + '_d'] = [x, y, -z || 0]
  }
  return out
}

export type DadosConjunto = { nome: string; eixo: string; casca: string[]; deslocamento: Desloc }
export const CONJUNTOS_FREIO = Object.fromEntries(
  CONJUNTOS_DE_FREIO.map((c) => [c, { ...CFG.conjuntos[c], deslocamento: espelharDeslocamento(CFG.conjuntos[c].deslocamento) }]),
) as Record<ConjuntoFreio, DadosConjunto>

/** As rodas saem junto na vista explodida, mas clicar nelas não abre o freio. */
export const ehRoda = (id: string) => id.startsWith('roda_')

/** Todas as peças dos freios (os três conjuntos, sem as rodas) mais a tubulação: o que o modo Funcionamento isola. */
export const IDS_FREIOS: string[] = [
  ...CONJUNTOS_DE_FREIO.flatMap((c) => Object.keys(CONJUNTOS_FREIO[c].deslocamento)).filter((id) => !ehRoda(id)),
  ...CIRCUITOS.flatMap((c) => CFG.circuitos[c].linhas),
]
export const CASCAS_FREIOS: string[] = CONJUNTOS_DE_FREIO.flatMap((c) => CONJUNTOS_FREIO[c].casca)

export const rotuloDaPeca = (id: string): string | undefined => (CFG.rotulos as Record<string, string>)[id.replace(/_d$/, '_e')]
