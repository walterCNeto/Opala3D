/**
 * Regras do modo "Circuitos": funções puras sobre o data/circuitos.json. As polilinhas dos fios ficam
 * no data/chicote.json, que só os módulos carregados sob demanda importam.
 */
import dados from '../data/circuitos.json'
import auxiliares from '../data/auxiliares.json'
import eletrica21 from '../data/eletrica21_cfg.json'

export type Passo = { de: string; fio: string; para: string }
export type Circuito = {
  id: string
  nome: string
  pag: number
  fusiveis?: number[]
  /** posição (em `disjuntores`) do disjuntor térmico que protege o circuito, fora da caixa de fusíveis */
  disjuntor?: number
  trechos: Passo[][]
  funcionamento: string
  observacao?: string
  simplificado?: boolean
  edicao_antiga?: string
}
export type Fusivel = { pos: number; rotulo: string; amperes: string; protege?: string }

export type Ponto = number[]
/** Um fio do data/chicote.json: o passo de um circuito, já com o lado e a polilinha (mm). */
export type Fio = Passo & { id: string; circuito: string; cadeia: number; passo: number; peca?: string; pontos: Ponto[] }

export const circuitos = dados.circuitos as Circuito[]
export const circuitoPorId = new Map(circuitos.map((c) => [c.id, c]))
export const fusiveis = dados.fusiveis as Fusivel[]
export const disjuntores = dados.disjuntores as (Fusivel & { estimado: boolean })[]
export const componentes = dados.componentes as Record<string, { nome: string }>
export const AVISO_MANUAL = dados.aviso

export const passosDe = (c: Circuito) => c.trechos.flat()

const direito = (id: string) => id.slice(0, -2) + '_d'
/** Nome do componente, também o do lado direito de uma peça "_e". */
export function nomeComponente(id: string) {
  if (componentes[id]) return componentes[id].nome
  const e = componentes[id.replace(/_d$/, '_e')]
  return e ? e.nome.replace(/ E(?=$| \()/, ' D') : id
}

/** Trechos cujo fio é uma peça já modelada (o mesmo mapa do tools/lote14.py). */
export function pecaDoFio({ de, fio, para }: Passo): string | undefined {
  if (de === 'bateria' && para === 'motor_partida') return 'cabo_bateria'
  if (de === 'bateria' && para === 'terra') return 'cabo_terra'
  if ((de === 'bobina' && para === 'distribuidor' && fio !== 'primário') || (de === 'distribuidor' && para === 'velas'))
    return 'cabos_vela'
}

/** Componentes físicos do circuito, com o lado direito das peças "_e". */
export function componentesDe(c: Circuito): string[] {
  const ids = passosDe(c)
    .flatMap((p) => [p.de, p.para])
    .filter((id) => id !== 'terra')
  return [...new Set(ids.flatMap((id) => (id.endsWith('_e') ? [id, direito(id)] : [id])))]
}

/** Tudo o que fica aceso no 3D: componentes, cabos prontos e o chicote do circuito. */
export function pecasDoCircuito(c: Circuito): string[] {
  const cabos = passosDe(c).flatMap((p) => pecaDoFio(p) ?? [])
  const lote21 = (eletrica21.por_circuito as Record<string, string[]>)[c.id] ?? [] // conectores, passa-fios, fusíveis, chave, limpador…
  return [...new Set([...componentesDe(c), ...cabos, `chicote_${c.id}`, ...lote21])]
}

/** Peça interna de um auxiliar (rotor, estator, solenoide…): vale o circuito do componente que a contém. */
export function componentePai(id: string): string {
  const conjunto = Object.values(auxiliares.conjuntos).find((c) => id in c.deslocamento)
  return Object.values(auxiliares.ligacoes).find((l) => conjunto && l.componente in conjunto.deslocamento)?.componente ?? id
}

export const circuitosDaPeca = (id: string) => circuitos.filter((c) => pecasDoCircuito(c).includes(componentePai(id)))

// ---------------------------------------------------------------- interruptores

export type Estado = {
  /** chave: desligada, acessórios (limpador, acendedor, rádio), ignição (tudo) e partida (volta sozinha à ignição ao soltar) */
  ignicao: 'desligada' | 'acessorios' | 'ignicao' | 'partida'
  /** motor funcionando (com a chave na ignição) */
  motor: boolean
  luzes: 'desligado' | 'faroletes' | 'farois'
  alta: boolean
  seta: 'desligada' | 'esquerda' | 'direita'
  freio: boolean
  re: boolean
  buzina: boolean
  limpador: boolean
  /** velocidade do limpador (1 ou 2), quando ligado */
  limpadorVel?: 1 | 2
  /** botão do lavador apertado */
  lavador?: boolean
  /** posições dos fusíveis queimados (o ramo de cada um fica sem corrente; os outros circuitos seguem) */
  queimados?: number[]
  acendedor: boolean
  porta: boolean
  capo: boolean
  portaMalas: boolean
}

export const DESLIGADO: Estado = {
  ignicao: 'desligada', motor: false, luzes: 'desligado', alta: false, seta: 'desligada', freio: false, re: false,
  buzina: false, limpador: false, acendedor: false, porta: false, capo: false, portaMalas: false,
}

export type Controle = Exclude<keyof Estado, 'queimados'>

/** Controles que fazem sentido em cada circuito. */
export const CONTROLES: Record<string, Controle[]> = {
  A: ['ignicao', 'motor'],
  C: ['ignicao'],
  D: ['ignicao'],
  E: ['limpador', 'limpadorVel', 'lavador', 'luzes'],
  F: ['luzes', 'alta'],
  G: ['luzes', 'porta'],
  H: ['ignicao', 'seta', 'freio', 're'],
  I: ['buzina'],
  J: ['acendedor', 'luzes', 'capo', 'portaMalas'],
  L: ['ignicao', 'motor'],
  M: ['ignicao', 'motor'],
  N: ['ignicao'],
}

const INICIAL: Record<string, Partial<Estado>> = {
  A: { ignicao: 'ignicao' },
  C: { ignicao: 'ignicao' },
  D: { ignicao: 'ignicao' },
  E: { ignicao: 'acessorios', limpador: true, luzes: 'faroletes' },
  F: { luzes: 'farois' },
  G: { luzes: 'faroletes', porta: true },
  H: { ignicao: 'ignicao', seta: 'esquerda', freio: true },
  I: { buzina: true },
  J: { ignicao: 'acessorios', acendedor: true, luzes: 'faroletes', capo: true, portaMalas: true },
  L: { ignicao: 'ignicao' },
  M: { ignicao: 'ignicao', motor: true },
  N: { ignicao: 'ignicao' },
}

/** Ao escolher um circuito ele já aparece funcionando. */
export const estadoInicial = (id: string): Estado => ({ ...DESLIGADO, ...INICIAL[id] })

const girando = (e: Estado) => e.motor && e.ignicao === 'ignicao'

/**
 * Posição do fusível que protege o ramo (circuito, cadeia, passo), do desenho do manual; undefined onde nenhum fusível o protege
 * (a lanterna XL do painel, a bateria até a caixa, os fios a montante da caixa). Sem `passo` vale o último trecho da cadeia.
 */
export function fusivelDoRamo(f: Pick<Fio, 'circuito' | 'cadeia'> & { passo?: number }): number | undefined {
  const p = f.passo ?? 99
  switch (f.circuito) {
    case 'E':
      return f.cadeia === 0 ? (p >= 1 ? 3 : undefined) : p >= 1 ? 9 : undefined
    case 'F':
      if (f.cadeia === 0) return p >= 3 ? 7 : undefined
      if (f.cadeia === 1) return p >= 1 ? 6 : undefined
      return f.cadeia === 3 && p >= 1 ? 9 : undefined
    case 'G':
      return f.cadeia === 0 ? (p >= 1 ? 8 : undefined) : 3
    case 'H':
      if (f.cadeia === 0) return p >= 1 ? 2 : undefined
      return f.cadeia === 1 ? (p >= 1 ? 4 : undefined) : 4
    case 'I':
      return 1 // a bobina do relé; sem ela o relé não fecha e a buzina fica muda
    case 'J':
      if (f.cadeia === 0) return p >= 1 ? 5 : undefined
      return f.cadeia === 1 ? (p >= 1 ? 8 : undefined) : 2
    case 'N': // o disjuntor térmico protege o que vem depois dele; a bobina do relé vem direto da chave
      if (f.cadeia === 0) return
      return f.cadeia === 1 && p < 1 ? undefined : 10
  }
}

/** Com corrente nos acessórios (chave em acessórios, ignição ou partida). */
export const comAcessorios = (e: Estado) => e.ignicao !== 'desligada'
/** Com corrente na ignição (ignição ou partida): painel, setas, ré, carga. */
export const comIgnicao = (e: Estado) => e.ignicao === 'ignicao' || e.ignicao === 'partida'

/** true se passa corrente pelo fio no estado dado dos interruptores e se o fusível do ramo não queimou. */
export function energizado(f: Pick<Fio, 'circuito' | 'cadeia' | 'fio' | 'de' | 'para'> & { passo?: number }, e: Estado): boolean {
  if (e.queimados?.length) {
    const n = fusivelDoRamo(f)
    if (n !== undefined && e.queimados.includes(n)) return false
  }
  return energizadoSemFusivel(f, e)
}

function energizadoSemFusivel(f: Pick<Fio, 'circuito' | 'cadeia' | 'fio' | 'de' | 'para'>, e: Estado): boolean {
  const chave = comIgnicao(e)
  const luzes = e.luzes !== 'desligado'
  const farois = e.luzes === 'farois'
  switch (f.circuito) {
    case 'A': // sem pressão o interruptor fecha à massa
      return chave && !girando(e)
    case 'C':
    case 'D':
    case 'N':
      return chave
    case 'E':
      return f.cadeia === 0 ? e.limpador && comAcessorios(e) : luzes
    case 'F':
      if (f.cadeia === 3) return luzes
      if (f.cadeia === 2) return farois && e.alta
      if (f.cadeia === 1) return farois && !e.alta
      if (f.fio === 'SN') return luzes
      if (f.fio === 'UH') return farois && e.alta
      return farois
    case 'G':
      return f.cadeia === 0 ? luzes : e.porta
    case 'H': {
      if (f.cadeia === 0) return e.freio
      if (f.cadeia === 3) return chave && e.re
      if (!chave || e.seta === 'desligada') return false
      // da chave do indicador para as lâmpadas, só o lado escolhido
      return f.de === 'chave_seta' ? f.para.endsWith(e.seta === 'esquerda' ? '_e' : '_d') : true
    }
    case 'I':
      return e.buzina
    case 'J':
      if (f.cadeia === 0) return e.acendedor && comAcessorios(e)
      return f.cadeia === 1 ? luzes && e.capo : e.portaMalas
    case 'L':
      if (f.fio === 'TP' || f.fio === 'XJ') return e.ignicao === 'partida'
      if (f.fio === 'alta tensão' || f.de === 'distribuidor') return e.ignicao === 'partida' || girando(e)
      return chave
    case 'M':
      if (f.fio === 'XG' || f.fio === 'UO/ZG') return chave && !girando(e) // luz BAT acesa
      if (f.fio === 'VC/VD') return chave
      return girando(e)
    default:
      return false
  }
}

/** Fios que piscam: os do automático das setas em diante. */
export const intermitente = (f: Pick<Fio, 'circuito' | 'cadeia' | 'de'>) =>
  f.circuito === 'H' && (f.cadeia === 2 || (f.cadeia === 1 && (f.de === 'pisca' || f.de === 'chave_seta')))

// posição do fusível de cada fio que entra ou sai da caixa, por circuito e código
const FUSIVEL_DO_FIO: Record<string, Record<string, number>> = {
  E: { SN: 3, VJ: 3, VM: 9, VP: 9 },
  F: { UH: 7, UL: 6, VM: 9, VP: 9 },
  G: { VM: 8, VG: 8, VA: 3 },
  H: { SN: 2, VF: 2, UO: 4, VC: 4 },
  I: { UM: 1 },
  J: { SN: 5, VO: 5, VM: 8, VG: 8, VJ: 2 },
}

export const fusivelDoFio = (f: Pick<Fio, 'circuito' | 'fio' | 'de' | 'para'>) =>
  f.de === 'caixa_fusiveis' || f.para === 'caixa_fusiveis' ? FUSIVEL_DO_FIO[f.circuito]?.[f.fio] : undefined

/** Há corrente nos motores dos vidros: chave em ignição e disjuntor térmico fechado. */
export const vidrosComCorrente = (e: Estado) =>
  energizado({ circuito: 'N', cadeia: 2, passo: 1, de: 'interruptor_vidro_diant_e', fio: 'UL', para: 'motor_vidro_diant_e' }, e)

/** Fusíveis com corrente. */
export const fusiveisAtivos = (fios: Fio[], e: Estado) =>
  [...new Set(fios.filter((f) => energizado(f, e)).flatMap((f) => fusivelDoFio(f) ?? []))].sort((a, b) => a - b)

/** Componentes por onde passa corrente no estado dado. */
export const componentesAtivos = (fios: Fio[], e: Estado) =>
  new Set(fios.filter((f) => energizado(f, e)).flatMap((f) => [f.de, f.para]).filter((id) => id !== 'terra'))

// ---------------------------------------------------------------- caminho da corrente

export const comprimento = (pontos: Ponto[]) =>
  pontos.reduce((s, p, i) => (i ? s + Math.hypot(...p.map((v, k) => v - pontos[i - 1][k])) : 0), 0)

/** Ponto a `d` mm do começo da polilinha. */
export function pontoEm(pontos: Ponto[], d: number): Ponto {
  for (let i = 1; i < pontos.length; i++) {
    const [a, b] = [pontos[i - 1], pontos[i]]
    const l = Math.hypot(...b.map((v, k) => v - a[k]))
    if (d <= l) {
      const t = l ? Math.max(0, d) / l : 0
      return a.map((v, k) => v + (b[k] - v) * t)
    }
    d -= l
  }
  return pontos[pontos.length - 1]
}

const FONTES = ['bateria', 'alternador']

export type NoCaminho<T> = T & { nivel: number; inicio: number }

/**
 * Ordena os fios no sentido da corrente, da fonte (bateria ou alternador; na falta, quem não é
 * alimentado por ninguém) até a massa. `nivel`: quantos fios há antes; `inicio`: a distância (mm)
 * da fonte ao começo do fio. Ciclos (a partida volta ao solenoide) são percorridos uma vez.
 */
export function ordenarCorrente<T extends Passo & { pontos?: Ponto[] }>(fios: T[]): NoCaminho<T>[] {
  const alimentados = new Set(fios.map((f) => f.para))
  const origens = [...new Set(fios.map((f) => f.de))]
  const fontes = origens.filter((n) => FONTES.includes(n) && (n === 'alternador' || !alimentados.has(n)))
  const raizes = fontes.length ? fontes : origens.filter((n) => !alimentados.has(n))
  const chegada = new Map<string, { nivel: number; inicio: number }>()
  const prontos = new Map<T, { nivel: number; inicio: number }>()
  const fila: string[] = []
  const semear = (n: string) => {
    chegada.set(n, { nivel: 0, inicio: 0 })
    fila.push(n)
  }
  raizes.forEach(semear)
  while (prontos.size < fios.length) {
    // trecho solto (ou só ciclo): vira mais uma origem
    if (!fila.length) semear(fios.find((f) => !prontos.has(f))!.de)
    const n = fila.shift()!
    const aqui = chegada.get(n)!
    for (const f of fios.filter((f) => f.de === n && !prontos.has(f))) {
      prontos.set(f, aqui)
      if (!chegada.has(f.para)) {
        chegada.set(f.para, { nivel: aqui.nivel + 1, inicio: aqui.inicio + comprimento(f.pontos ?? []) })
        fila.push(f.para)
      }
    }
  }
  return fios.map((f) => ({ ...f, ...prontos.get(f)! })).sort((a, b) => a.nivel - b.nivel)
}
