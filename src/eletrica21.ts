/**
 * Elétrica do lote 21: a chave de ignição em quatro posições, os fusíveis que queimam, o limpador de para-brisa (cinemática do
 * mecanismo de quatro barras), a corrente estimada por circuito e a tensão estimada do sistema.
 *
 * Funções puras. As formas (data/eletrica21.json) só dizem QUAL fonte move cada grupo; o valor sai daqui. As constantes
 * geométricas do limpador vêm de data/eletrica21_cfg.json, gravado por tools/lote21.py com a MESMA conta (tests/eletrica21.test.ts
 * confere as duas).
 *
 * Tudo que é número elétrico aqui é uma ESTIMATIVA DIDÁTICA (potências típicas das lâmpadas e motores), não medição do carro.
 */
import cfg from '../data/eletrica21_cfg.json'
import { CFG } from './auxiliares'
import { circuitoPorId, comAcessorios, energizado, fusivelDoRamo, type Estado } from './circuitos'

const RAD = Math.PI / 180
const lim = (v: number, min = 0, max = 1) => Math.min(max, Math.max(min, v))

// ---------------------------------------------------------------- chave de ignição

export type PosicaoChave = Estado['ignicao']
/** A ordem em que a chave gira (a partida volta sozinha à ignição quando se solta). */
export const POSICOES_CHAVE: PosicaoChave[] = ['desligada', 'acessorios', 'ignicao', 'partida']
export const ROTULO_CHAVE: Record<PosicaoChave, string> = { desligada: 'Desligada', acessorios: 'Acessórios', ignicao: 'Ignição', partida: 'Partida' }
/** Giro da chave no cilindro (graus) em cada posição; a fonte `chave_posicao` vai de 0 a 1 sobre 90°. */
export const GRAU_CHAVE: Record<PosicaoChave, number> = { desligada: 0, acessorios: 30, ignicao: 60, partida: 90 }

/** Os circuitos do data/circuitos.json que cada posição da chave alimenta (com os demais interruptores em repouso). */
export const CIRCUITOS_DA_CHAVE: Record<PosicaoChave, string[]> = {
  desligada: [],
  acessorios: ['E', 'J'], // limpador e acendedor passam a ter corrente (se ligados), o resto não
  ignicao: ['A', 'C', 'D', 'E', 'H', 'J', 'M', 'N'], // painel, luz de óleo/carga, setas, ré; a carga M só com o motor girando
  partida: ['A', 'C', 'D', 'E', 'H', 'J', 'L', 'M', 'N'], // e o motor de partida (L)
}

/** Passos da sequência de girar a chave até o motor pegar: o que acende em cada um e quanto tempo dura (s). */
export const SEQUENCIA_PARTIDA: { chave: PosicaoChave; motor: boolean; duracao: number; texto: string }[] = [
  { chave: 'acessorios', motor: false, duracao: 0.9, texto: 'Acessórios: limpador e acendedor têm corrente; o painel segue apagado.' },
  { chave: 'ignicao', motor: false, duracao: 1.1, texto: 'Ignição: acendem as luzes-espia de óleo e de carga e o painel lê (ainda sem motor).' },
  { chave: 'partida', motor: false, duracao: 1.2, texto: 'Partida: o solenoide engrena o pinhão e o motor de partida gira o volante.' },
  { chave: 'ignicao', motor: true, duracao: 0, texto: 'Motor pegou: a chave volta à ignição, o alternador carrega e as luzes-espia apagam.' },
]

// ---------------------------------------------------------------- caixa de fusíveis

/** Amperagem de cada posição (1 a 9) no carro modelado (tools/lote21.py: buzina dupla, acendedor sem desembaçador). */
export const AMPERES_FUSIVEL: number[] = cfg.amperes
export const FUSIVEIS = AMPERES_FUSIVEL.map((_, i) => i + 1)

/** Circuitos (data/circuitos.json) que cada fusível protege, e o que fica sem corrente quando ele queima. */
export const CIRCUITOS_DO_FUSIVEL: Record<number, string[]> = (() => {
  const m: Record<number, string[]> = {}
  for (const c of circuitoPorId.values())
    c.trechos.forEach((cadeia, k) =>
      cadeia.forEach((_, passo) => {
        const n = fusivelDoRamo({ circuito: c.id, cadeia: k, passo })
        if (n !== undefined && !c.disjuntor && !(m[n] ??= []).includes(c.id)) m[n].push(c.id) // o disjuntor não é fusível da caixa
      }),
    )
  return m
})()

/** Quem recebe a luz acesa na posição do relé do 3D (o LED do soquete). */
export const RELES = ['rele:ac', 'rele:neblina'] as const

// ---------------------------------------------------------------- limpador do para-brisa

export type LimpadorCfg = typeof cfg.limpador
export const LIMPADOR = cfg.limpador
/** Voltas da manivela por segundo nas velocidades 1 e 2 (didático; o motor real faz cerca de 45 e 70 rpm no eixo de saída). */
export const HZ_LIMPADOR: Record<1 | 2, number> = { 1: 0.7, 2: 1.1 }
/** Voltas da bomba do lavador por segundo (animação). */
export const HZ_LAVADOR = 6

export type CinematicaLimpador = { psi: number; pinoManivela: [number, number]; pinoAlavanca: [number, number] }

/** Mesma conta de tools/lote21.py: o mecanismo de quatro barras (manivela, haste, alavanca) no plano do mecanismo; (u, v) = (z, subida pelo vidro). */
export function cinematicaLimpador(fase: number, c: LimpadorCfg = LIMPADOR): CinematicaLimpador {
  const a = c.manivela.alfa_park + 2 * Math.PI * fase
  const P: [number, number] = [c.manivela.centro[0] + c.manivela.raio * Math.cos(a), c.manivela.centro[1] + c.manivela.raio * Math.sin(a)]
  const piv = [c.pivo_d_u, c.pivo_v]
  const dx = P[0] - piv[0]
  const dy = P[1] - piv[1]
  const d = Math.hypot(dx, dy)
  const aa = (c.alavanca ** 2 - c.manivela.haste ** 2 + d ** 2) / (2 * d)
  const h = Math.sqrt(Math.max(0, c.alavanca ** 2 - aa ** 2))
  const base = [piv[0] + (aa * dx) / d, piv[1] + (aa * dy) / d]
  const cands: [number, number][] = [
    [base[0] + (h * dy) / d, base[1] - (h * dx) / d],
    [base[0] - (h * dy) / d, base[1] + (h * dx) / d],
  ]
  const meio = (c.psi_park + c.psi_max) / 2
  let melhor: { psi: number; q: [number, number] } | undefined
  for (const q of cands) {
    const psi = Math.atan2(-(q[1] - c.pivo_v), -(q[0] - c.pivo_d_u)) / RAD
    if (!melhor || Math.abs(psi - meio) < Math.abs(melhor.psi - meio)) melhor = { psi, q }
  }
  return { psi: melhor!.psi, pinoManivela: P, pinoAlavanca: melhor!.q }
}

const norma = (v: number, [a, b]: number[]) => (b === a ? 0 : lim((v - a) / (b - a)))
const REF = cinematicaLimpador(0)

/** As fontes do limpador (0 a 1) para a fase de 0 a 1: o braço, a haste do motor e a haste entre os mancais. */
export function fontesLimpador(fase: number) {
  const k = cinematicaLimpador(fase)
  const f = LIMPADOR.faixas
  const beta0 = Math.atan2(REF.pinoAlavanca[1] - REF.pinoManivela[1], REF.pinoAlavanca[0] - REF.pinoManivela[0])
  const b = Math.atan2(k.pinoAlavanca[1] - k.pinoManivela[1], k.pinoAlavanca[0] - k.pinoManivela[0]) - beta0
  const rot = (Math.atan2(Math.sin(b), Math.cos(b))) / RAD
  return {
    psi: norma(k.psi, f.psi),
    l1_rot: norma(rot, f.l1_rot),
    l1_du: norma(k.pinoManivela[0] - REF.pinoManivela[0], f.l1_du),
    l1_dv: norma(k.pinoManivela[1] - REF.pinoManivela[1], f.l1_dv),
    l2_du: norma(k.pinoAlavanca[0] - REF.pinoAlavanca[0], f.l2_du),
    l2_dv: norma(k.pinoAlavanca[1] - REF.pinoAlavanca[1], f.l2_dv),
  }
}

export type EntradaLimpador = {
  /** posição do interruptor: 0 desligado, 1 e 2 as velocidades */
  vel: 0 | 1 | 2
  /** o motor tem corrente (chave em acessórios ou mais e o fusível 3 inteiro) */
  corrente: boolean
}

/**
 * Um passo (s) da fase do limpador (0 a 1). Ligado e com corrente: gira à velocidade escolhida. Desligado, o contato de estacionamento
 * mantém a corrente até o braço chegar ao pé do vidro (fase 0), onde o motor para. Sem corrente (chave desligada, fusível queimado) o
 * motor para onde estiver.
 */
export function passoLimpador(fase: number, dt: number, e: EntradaLimpador): number {
  if (!e.corrente) return fase
  if (e.vel === 1 || e.vel === 2) return (fase + HZ_LIMPADOR[e.vel] * dt) % 1
  if (fase <= 0) return 0
  const n = fase + HZ_LIMPADOR[1] * dt
  return n >= 1 ? 0 : n
}

/** O limpador do estado do circuito: velocidade (0 desligado) e se há corrente. */
export function entradaDoLimpador(e: Estado): EntradaLimpador {
  return { vel: e.limpador ? (e.limpadorVel ?? 1) : 0, corrente: comAcessorios(e) && !e.queimados?.includes(3) }
}

/** Ponto (mm, referencial do carro) do plano do braço a partir de (u, v, w) do plano do limpador. */
export function pontoDoLimpador(u: number, v: number, w: number, c: LimpadorCfg = LIMPADOR): [number, number, number] {
  const [ox, oy, oz] = c.origem
  return [ox + c.sobe[0] * v + c.normal[0] * w, oy + c.sobe[1] * v + c.normal[1] * w, oz + u + c.sobe[2] * v + c.normal[2] * w]
}

/** As pontas da palheta (mm, carro) com o braço a `psi` graus: [raiz da borracha, ponta]; `lado` é o pivô (E ou D). */
export function pontasDaPalheta(lado: 'e' | 'd', psi: number, c: LimpadorCfg = LIMPADOR): [[number, number, number], [number, number, number]] {
  const u = lado === 'e' ? c.pivo_e_u : c.pivo_d_u
  const p = psi * RAD
  const ponto = (r: number) => pontoDoLimpador(u + r * Math.cos(p), c.pivo_v + r * Math.sin(p), 0, c)
  return [ponto(c.palheta[0]), ponto(c.palheta[1])]
}

// ---------------------------------------------------------------- corrente e tensão (estimativas didáticas)

export type Carga = {
  id: string
  nome: string
  circuito: string
  cadeia: number
  passo: number
  /** corrente (A) com a carga ligada */
  amperes: (e: Estado) => number
}

/** Cargas por circuito, no ramo do manual que as alimenta. Potências típicas: 55/60 W dos faróis, 21 W das lanternas, etc. (12 V). */
export const CARGAS: Carga[] = [
  { id: 'limpador', nome: 'Motor do limpador', circuito: 'E', cadeia: 0, passo: 2, amperes: (e) => ((e.limpadorVel ?? 1) === 2 ? 6 : 4) },
  { id: 'painel', nome: 'Iluminação do painel', circuito: 'E', cadeia: 1, passo: 1, amperes: () => 1.2 },
  { id: 'alta', nome: 'Faróis (luz alta)', circuito: 'F', cadeia: 0, passo: 3, amperes: () => 9.6 },
  { id: 'baixa', nome: 'Faróis (luz baixa)', circuito: 'F', cadeia: 1, passo: 1, amperes: () => 8.8 },
  { id: 'faroletes', nome: 'Faroletes', circuito: 'F', cadeia: 3, passo: 1, amperes: () => 1.7 },
  { id: 'lanternas', nome: 'Lanternas traseiras e da placa', circuito: 'G', cadeia: 0, passo: 1, amperes: () => 1.6 },
  { id: 'teto', nome: 'Luz do teto', circuito: 'G', cadeia: 1, passo: 0, amperes: () => 1.7 },
  { id: 'freio', nome: 'Lanternas de freio', circuito: 'H', cadeia: 0, passo: 2, amperes: () => 3.4 },
  { id: 'setas', nome: 'Setas (média, pisca)', circuito: 'H', cadeia: 1, passo: 3, amperes: () => 3.4 },
  { id: 're', nome: 'Luzes de ré', circuito: 'H', cadeia: 3, passo: 1, amperes: () => 3.4 },
  { id: 'bobina_rele', nome: 'Bobina do relé da buzina', circuito: 'I', cadeia: 1, passo: 0, amperes: () => 0.3 },
  { id: 'acendedor', nome: 'Acendedor de cigarros', circuito: 'J', cadeia: 0, passo: 2, amperes: () => 8 },
  { id: 'cofre', nome: 'Luz do cofre do motor', circuito: 'J', cadeia: 1, passo: 1, amperes: () => 0.4 },
  { id: 'mala', nome: 'Luz do porta-malas', circuito: 'J', cadeia: 2, passo: 0, amperes: () => 0.4 },
]

/** A corrente da buzina e da partida não passa pela caixa de fusíveis (vai direto da bateria, pelo relé ou pelo solenoide). */
export const SEM_FUSIVEL = { buzina: 14, partida: 150 } as const
/** O motor da bomba do lavador (A), no fusível 3 junto do limpador. */
export const CORRENTE_LAVADOR = 2

export type CorrenteDoCircuito = { circuito: string; amperes: number; fusiveis: number[]; cargas: { nome: string; amperes: number; fusivel?: number }[] }

const passoDe = (c: Carga) => circuitoPorId.get(c.circuito)!.trechos[c.cadeia][c.passo]
const viva = (c: Carga, e: Estado) => energizado({ circuito: c.circuito, cadeia: c.cadeia, passo: c.passo, ...passoDe(c) }, e)

/** Corrente estimada por circuito (A) e o fusível que protege cada carga, no estado dado; fusível queimado: carga sem corrente. */
export function correntesPorCircuito(e: Estado): CorrenteDoCircuito[] {
  const por = new Map<string, CorrenteDoCircuito>()
  const pega = (id: string) => {
    let c = por.get(id)
    if (!c) por.set(id, (c = { circuito: id, amperes: 0, fusiveis: [], cargas: [] }))
    return c
  }
  for (const carga of CARGAS) {
    if (!viva(carga, e)) continue
    const c = pega(carga.circuito)
    const a = carga.amperes(e)
    const f = fusivelDoRamo(carga)
    c.amperes += a
    c.cargas.push({ nome: carga.nome, amperes: a, fusivel: f })
    if (f !== undefined && !c.fusiveis.includes(f)) c.fusiveis.push(f)
  }
  if (e.lavador && comAcessorios(e) && !e.queimados?.includes(3)) {
    const c = pega('E')
    c.amperes += CORRENTE_LAVADOR
    c.cargas.push({ nome: 'Bomba do lavador', amperes: CORRENTE_LAVADOR, fusivel: 3 })
    if (!c.fusiveis.includes(3)) c.fusiveis.push(3)
  }
  if (e.buzina && !e.queimados?.includes(1)) {
    const c = pega('I')
    c.amperes += SEM_FUSIVEL.buzina
    c.cargas.push({ nome: 'Buzinas (pelo relé, direto da bateria)', amperes: SEM_FUSIVEL.buzina })
  }
  if (e.ignicao === 'partida') {
    const c = pega('L')
    c.amperes += SEM_FUSIVEL.partida
    c.cargas.push({ nome: 'Motor de partida (cabo grosso, sem fusível)', amperes: SEM_FUSIVEL.partida })
  }
  return [...por.values()].map((c) => ({ ...c, amperes: +c.amperes.toFixed(1), fusiveis: c.fusiveis.sort((a, b) => a - b) }))
}

/** Corrente que cada fusível (1 a 9) carrega agora. */
export function correntePorFusivel(e: Estado): Record<number, number> {
  const m: Record<number, number> = {}
  for (const c of correntesPorCircuito(e)) for (const x of c.cargas) if (x.fusivel !== undefined) m[x.fusivel] = (m[x.fusivel] ?? 0) + x.amperes
  return m
}

/** Corrente total (A) consumida pelos circuitos do estado. */
export const correnteTotal = (e: Estado) => correntesPorCircuito(e).reduce((s, c) => s + c.amperes, 0)

export type Eletrica = {
  /** tensão estimada nos bornes da bateria (V), com três decimais */
  tensao: number
  /** quem a fornece */
  fonte: 'bateria' | 'alternador'
  /** corrente de carga (+) ou descarga (-) da bateria (A), estimada */
  carga: number
  corrente: number
}

/** Bateria (12,6 V, 0,02 Ω interna), tensão sob partida e o regulador do alternador: os números do data/auxiliares.json (didáticos). */
export const BATERIA = { v0: CFG.eletrica.bateria_v, vPartida: CFG.eletrica.partida_v, r: 0.02, regulador: CFG.eletrica.regulada_v, rpmCarga: 500 }

/** Tensão estimada nos bornes da bateria, com três decimais. É uma estimativa didática: não há medição nem curva real da bateria. */
export function tensaoEstimada(e: Estado, rpm: number): Eletrica {
  const corrente = correnteTotal(e)
  const girando = e.motor && e.ignicao === 'ignicao'
  if (girando && rpm >= BATERIA.rpmCarga) {
    // o regulador segura a tensão; com a carga alta o alternador não dá conta e ela cai um pouco
    const v = BATERIA.regulador - Math.max(0, corrente - 30) * 0.015
    return { tensao: +v.toFixed(3), fonte: 'alternador', carga: +Math.max(0, 40 - corrente).toFixed(1), corrente }
  }
  if (e.ignicao === 'partida') {
    const v = BATERIA.vPartida - BATERIA.r * (corrente - SEM_FUSIVEL.partida)
    return { tensao: +v.toFixed(3), fonte: 'bateria', carga: -corrente, corrente }
  }
  return { tensao: +(BATERIA.v0 - BATERIA.r * corrente).toFixed(3), fonte: 'bateria', carga: -corrente, corrente }
}

// ---------------------------------------------------------------- fontes das formas

/** Nomes de `fonte` de data/eletrica21.json que não dependem do parâmetro (os com parâmetro são `queimado:N`). */
export const FONTES_ELETRICA = [
  'caixa_aberta', 'chave_posicao', 'freio_pedal', 're_engatada', 'porta_aberta', 'fase_lavador', 'limp_fase', 'limp_psi',
  'limp_l1_rot', 'limp_l1_du', 'limp_l1_dv', 'limp_l2_du', 'limp_l2_dv', 'rele:ac', 'rele:neblina',
] as const
export type FonteEletrica = (typeof FONTES_ELETRICA)[number]
export const fonteEletricaValida = (nome: string) =>
  (FONTES_ELETRICA as readonly string[]).includes(nome) || /^queimado:[1-9]$/.test(nome)

/** O que o contexto do quadro entrega às fontes do lote 21. */
export type ContextoEletrica = {
  chave: PosicaoChave
  freio: boolean
  re: boolean
  porta: boolean
  caixaFusiveis: number
  queimados: number[]
  limpFase: number
  lavFase: number
  compressorAcoplado: boolean
}

export function valorEletrica(nome: string, c: ContextoEletrica): number {
  const q = /^queimado:([1-9])$/.exec(nome)
  if (q) return c.queimados.includes(+q[1]) ? 1 : 0
  switch (nome as FonteEletrica) {
    case 'caixa_aberta':
      return lim(c.caixaFusiveis)
    case 'chave_posicao':
      return GRAU_CHAVE[c.chave] / 90
    case 'freio_pedal':
      return c.freio ? 1 : 0
    case 're_engatada':
      return c.re ? 1 : 0
    case 'porta_aberta':
      return c.porta ? 1 : 0
    case 'fase_lavador':
      return c.lavFase
    case 'limp_fase':
      return c.limpFase
    case 'limp_psi':
    case 'limp_l1_rot':
    case 'limp_l1_du':
    case 'limp_l1_dv':
    case 'limp_l2_du':
    case 'limp_l2_dv':
      return fontesLimpador(c.limpFase)[nome.slice(5) as 'psi']
    case 'rele:ac':
      return c.compressorAcoplado ? 1 : 0
    case 'rele:neblina':
      return 0 // o carro não tem os faróis de neblina modelados
  }
  throw new Error(`fonte desconhecida: ${nome}`)
}
