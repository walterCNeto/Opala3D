/**
 * Biblioteca procedural de fixadores: dimensões por norma a partir da rosca e geometria do corpo (a rosca não
 * é modelada). Métrico ISO (ISO 4014/4017/4032/7040, DIN 6921 e 127, ISO 7089) e polegada UNC/UNF (ASME B18.2.1,
 * B18.2.2, B18.21.1 e SAE F844). Comprimentos em mm; as geometrias saem em metros, com o assento do fixador em
 * y = 0 e a cabeça (ou a ponta livre) para +y; o parafuso entra na peça por -y.
 */
import { BufferGeometry, CylinderGeometry, Euler, LatheGeometry, Matrix4, Quaternion, TorusGeometry, Vector2, Vector3 } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { pecas, type Peca, type PontoFixacao, type TipoFixador } from './data'

const MM = 1 / 1000
const POL = 25.4

// ---------------------------------------------------------------- rosca

export type Rosca = { sistema: 'metrico' | 'polegada'; /** diâmetro nominal, mm */ d: number }

/** "M8" → métrico 8 mm; "3/8" → polegada 9,525 mm. Qualquer outra coisa: undefined. */
export function lerRosca(rosca: string): Rosca | undefined {
  const m = /^M(\d+(?:[.,]\d+)?)$/.exec(rosca)
  if (m) return { sistema: 'metrico', d: Number(m[1].replace(',', '.')) }
  const f = /^(\d+)\/(\d+)$/.exec(rosca)
  return f ? { sistema: 'polegada', d: (Number(f[1]) / Number(f[2])) * POL } : undefined
}

// fios por polegada da série grossa (UNC) e fina (UNF)
const UNC: Record<string, number> = { '1/4': 20, '5/16': 18, '3/8': 16, '7/16': 14, '1/2': 13, '9/16': 12, '5/8': 11, '3/4': 10 }
const UNF: Record<string, number> = { '1/4': 28, '5/16': 24, '3/8': 24, '7/16': 20, '1/2': 20, '9/16': 18, '5/8': 18, '3/4': 16 }

/** "M8", "3/8 UNC", "3/8-24 UNF" ou "M10 × 1,5": o nome da rosca como se lê no catálogo. */
export function nomeDaRosca(rosca: string, passo?: number): string {
  const r = lerRosca(rosca)
  if (r?.sistema === 'polegada') {
    const serie = passo === UNC[rosca] ? ' UNC' : passo === UNF[rosca] ? ' UNF' : ''
    return `${rosca}${passo ? `-${passo}` : ''}${serie}`
  }
  return passo ? `${rosca} × ${String(passo).replace('.', ',')}` : rosca
}

// ---------------------------------------------------------------- dimensões

/** Todas em mm. chave = largura entre faces do sextavado; folga = diâmetro do furo da arruela. */
export type Dimensoes = {
  /** Diâmetro nominal da rosca. */
  d: number
  chave: number
  /** Altura da cabeça do parafuso sextavado. */
  alturaCabeca: number
  /** Parafuso flangeado (DIN 6921): diâmetro e espessura da flange, altura total da cabeça e chave do sextavado. */
  flange: { d: number; e: number; altura: number; chave: number }
  /** Altura da porca; a trava (náilon) leva mais. */
  alturaPorca: number
  alturaPorcaTrava: number
  /** Arruela lisa e de pressão: diâmetro interno, externo e espessura. */
  lisa: { di: number; de: number; e: number }
  pressao: { di: number; de: number; e: number }
  comprimento?: number
  /** As cotas vêm das tabelas da norma; false = proporções, para uma rosca fora delas. */
  tabelada: boolean
}

type Linha = {
  chave: number
  cabeca: number
  porca: number
  /** porca-trava: altura total (ISO 7040 / DIN 985) */
  trava: number
  lisa: [number, number, number]
  pressao: [number, number, number]
  /** DIN 6921 / flange: diâmetro, altura total da cabeça, chave */
  flange: [number, number, number]
}

const TAB_METRICA: Record<number, Linha> = {
  5: { chave: 8, cabeca: 3.5, porca: 4.7, trava: 5, lisa: [5.3, 10, 1], pressao: [5.1, 9.2, 1.2], flange: [11.8, 5.4, 8] },
  6: { chave: 10, cabeca: 4, porca: 5.2, trava: 6, lisa: [6.4, 12, 1.6], pressao: [6.1, 11.8, 1.6], flange: [14.2, 6.6, 10] },
  8: { chave: 13, cabeca: 5.3, porca: 6.8, trava: 8, lisa: [8.4, 16, 1.6], pressao: [8.1, 14.8, 2], flange: [17.9, 8.1, 13] },
  10: { chave: 16, cabeca: 6.4, porca: 8.4, trava: 10, lisa: [10.5, 20, 2], pressao: [10.2, 18.1, 2.5], flange: [22.3, 10, 15] },
  12: { chave: 18, cabeca: 7.5, porca: 10.8, trava: 12, lisa: [13, 24, 2.5], pressao: [12.2, 21.1, 3], flange: [26.6, 11.8, 18] },
  14: { chave: 21, cabeca: 8.8, porca: 12.8, trava: 14, lisa: [15, 28, 2.5], pressao: [14.2, 24.1, 3.5], flange: [31, 13.5, 21] },
  16: { chave: 24, cabeca: 10, porca: 14.8, trava: 16, lisa: [17, 30, 3], pressao: [16.2, 27.4, 3.5], flange: [35, 15, 24] },
}

/** Polegadas: chave e altura da cabeça (B18.2.1), altura da porca (B18.2.2), arruela SAE e de pressão regular. */
const TAB_POLEGADA: Record<string, { chave: number; cabeca: number; porca: number; lisa: [number, number, number]; pressao: [number, number, number] }> = {
  '1/4': { chave: 7 / 16, cabeca: 11 / 64, porca: 7 / 32, lisa: [0.281, 0.625, 0.065], pressao: [0.262, 0.489, 0.062] },
  '5/16': { chave: 1 / 2, cabeca: 13 / 64, porca: 17 / 64, lisa: [0.344, 0.688, 0.065], pressao: [0.328, 0.586, 0.078] },
  '3/8': { chave: 9 / 16, cabeca: 15 / 64, porca: 21 / 64, lisa: [0.406, 0.812, 0.065], pressao: [0.395, 0.683, 0.094] },
  '7/16': { chave: 5 / 8, cabeca: 9 / 32, porca: 3 / 8, lisa: [0.469, 0.922, 0.065], pressao: [0.459, 0.779, 0.109] },
  '1/2': { chave: 3 / 4, cabeca: 5 / 16, porca: 7 / 16, lisa: [0.531, 1.062, 0.095], pressao: [0.526, 0.873, 0.125] },
  '9/16': { chave: 13 / 16, cabeca: 23 / 64, porca: 31 / 64, lisa: [0.594, 1.156, 0.095], pressao: [0.59, 0.971, 0.141] },
  '5/8': { chave: 15 / 16, cabeca: 25 / 64, porca: 35 / 64, lisa: [0.656, 1.312, 0.095], pressao: [0.655, 1.079, 0.156] },
  '3/4': { chave: 9 / 8, cabeca: 15 / 32, porca: 41 / 64, lisa: [0.812, 1.469, 0.134], pressao: [0.786, 1.271, 0.188] },
}

const FLANGE_E = (d: number) => Math.max(1.4, 0.18 * d)

/** Dimensões (mm) do fixador de rosca `rosca`, por norma; as proporções cobrem uma rosca que as tabelas não têm. */
export function dimensoes(rosca: string, comprimento?: number): Dimensoes {
  const r = lerRosca(rosca) ?? { sistema: 'metrico' as const, d: 8 }
  const { d } = r
  let linha: Linha | undefined
  if (r.sistema === 'metrico') linha = TAB_METRICA[d]
  else {
    const t = TAB_POLEGADA[rosca]
    if (t) {
      const [fd, fh] = [1.4 * t.chave * POL, 0.85 * d]
      linha = {
        chave: t.chave * POL,
        cabeca: t.cabeca * POL,
        porca: t.porca * POL,
        trava: 1.35 * t.porca * POL,
        lisa: t.lisa.map((v) => v * POL) as [number, number, number],
        pressao: t.pressao.map((v) => v * POL) as [number, number, number],
        flange: [fd, fh, t.chave * POL],
      }
    }
  }
  const tabelada = !!linha
  linha ??= {
    chave: 1.6 * d,
    cabeca: 0.65 * d,
    porca: 0.8 * d,
    trava: 1.1 * d,
    lisa: [d * 1.05 + 0.3, 2 * d, Math.max(0.8, 0.15 * d)],
    pressao: [d * 1.02, 1.8 * d, Math.max(1, 0.2 * d)],
    flange: [1.9 * d, 1.0 * d, 1.5 * d],
  }
  const [fd, fh, fc] = linha.flange
  const e = FLANGE_E(d)
  return {
    d,
    chave: linha.chave,
    alturaCabeca: linha.cabeca,
    flange: { d: fd, e, altura: fh, chave: fc },
    alturaPorca: linha.porca,
    alturaPorcaTrava: linha.trava,
    lisa: { di: linha.lisa[0], de: linha.lisa[1], e: linha.lisa[2] },
    pressao: { di: linha.pressao[0], de: linha.pressao[1], e: linha.pressao[2] },
    ...(comprimento !== undefined && { comprimento }),
    tabelada,
  }
}

// ---------------------------------------------------------------- geometria

const SEG = 20

/** Prisma sextavado de raio circunscrito chave/√3, de y0 a y0 + h. */
function sextavado(chave: number, h: number, y0: number): BufferGeometry {
  const g = new CylinderGeometry(chave / Math.sqrt(3), chave / Math.sqrt(3), h, 6, 1)
  g.translate(0, y0 + h / 2, 0)
  return g
}

function cilindro(d: number, h: number, y0: number, seg = 12): BufferGeometry {
  const g = new CylinderGeometry(d / 2, d / 2, h, seg, 1)
  g.translate(0, y0 + h / 2, 0)
  return g
}

function anel(di: number, de: number, e: number, y0 = 0): BufferGeometry {
  const g = new LatheGeometry(
    [new Vector2(di / 2, 0), new Vector2(de / 2, 0), new Vector2(de / 2, e), new Vector2(di / 2, e), new Vector2(di / 2, 0)],
    SEG,
  )
  g.translate(0, y0, 0)
  return g
}

/**
 * Argola da presilha (mm): espessura da chapa e raio do centro do aro. Sem `comprimento`, o raio sai da rosca; com ele
 * (a presilha de uma linha), `comprimento` é o diâmetro do tubo ou da mangueira que ela abraça.
 */
export function argolaDaPresilha(rosca: string, comprimento?: number): { e: number; raio: number; altura: number } {
  const { d } = dimensoes(rosca)
  const e = Math.max(1, 0.25 * d)
  const raio = comprimento === undefined ? 0.62 * (0.9 * d + 3) : comprimento / 2 + 0.55 * e
  return { e, raio, altura: raio + e }
}

/** Geometria (em mm) do corpo de cada tipo; a rosca fica lisa. */
function corpoMm(tipo: TipoFixador, rosca: string, comprimento: number | undefined): BufferGeometry {
  const dim = dimensoes(rosca, comprimento)
  const L = comprimento ?? 4 * dim.d
  switch (tipo) {
    case 'parafuso_sextavado':
      return mergeGeometries([sextavado(dim.chave, dim.alturaCabeca, 0), cilindro(dim.d, L, -L)])!
    case 'parafuso_flangeado': {
      return mergeGeometries([
        anel(0.01, dim.flange.d, dim.flange.e),
        sextavado(dim.flange.chave, dim.flange.altura - dim.flange.e, dim.flange.e),
        cilindro(dim.d, L, -L),
      ])!
    }
    case 'porca':
      return sextavado(dim.chave, dim.alturaPorca, 0)
    case 'porca_trava': {
      // sextavado e a coroa de náilon (sem a rosca, fechada)
      const base = 0.62 * dim.alturaPorcaTrava
      return mergeGeometries([sextavado(dim.chave, base, 0), cilindro(0.86 * dim.chave, dim.alturaPorcaTrava - base, base, SEG)])!
    }
    case 'arruela_lisa':
      return anel(dim.lisa.di, dim.lisa.de, dim.lisa.e)
    case 'arruela_pressao':
      return anel(dim.pressao.di, dim.pressao.de, dim.pressao.e)
    case 'prisioneiro':
      // 40 % da peça dentro do furo roscado; o resto, para fora
      return cilindro(dim.d, L, -0.4 * L)
    case 'presilha': {
      // abraçadeira em P: chapa de fixação e a argola do tubo (eixo paralelo à superfície)
      const { e, raio } = argolaDaPresilha(rosca, comprimento)
      const placa = new CylinderGeometry(raio * 1.45, raio * 1.45, e, 4, 1)
      placa.rotateY(Math.PI / 4)
      placa.translate(0, e / 2, 0)
      const argola = new TorusGeometry(raio, e * 0.55, 8, 18)
      argola.translate(0, raio + e, 0)
      return mergeGeometries([placa, argola])!
    }
  }
}

const cacheGeometria = new Map<string, BufferGeometry>()

/** Geometria do tipo e medida, em metros (compartilhada: um InstancedMesh por tipo e medida). */
export function geometriaFixador(tipo: TipoFixador, rosca: string, comprimento?: number): BufferGeometry {
  const chave = chaveMedida({ tipo, rosca, comprimento })
  let g = cacheGeometria.get(chave)
  if (!g) {
    g = corpoMm(tipo, rosca, comprimento)
    g.scale(MM, MM, MM)
    g.computeBoundingSphere()
    cacheGeometria.set(chave, g)
  }
  return g
}

// ---------------------------------------------------------------- pontos

export type EntradaFixador = { peca: Peca; indice: number; ponto: PontoFixacao }

/** Um InstancedMesh por tipo e medida: tipo, rosca e comprimento. */
export const chaveMedida = (p: Pick<PontoFixacao, 'tipo' | 'rosca' | 'comprimento'>) => `${p.tipo}|${p.rosca}|${p.comprimento ?? ''}`

export type GrupoFixador = { chave: string; tipo: TipoFixador; rosca: string; comprimento?: number; entradas: EntradaFixador[] }

/** Agrupa os pontos de todas as peças (já espelhadas) por tipo e medida. */
export function agruparFixadores(lista: Peca[]): GrupoFixador[] {
  const grupos = new Map<string, GrupoFixador>()
  for (const peca of lista)
    peca.pontos_fixacao?.forEach((ponto, indice) => {
      const chave = chaveMedida(ponto)
      let g = grupos.get(chave)
      if (!g) grupos.set(chave, (g = { chave, tipo: ponto.tipo, rosca: ponto.rosca, comprimento: ponto.comprimento, entradas: [] }))
      g.entradas.push({ peca, indice, ponto })
    })
  return [...grupos.values()]
}

export const GRUPOS_FIXADOR = agruparFixadores(pecas)

/** Quantos fixadores há no total, e em quantos tipos e medidas (um InstancedMesh cada). */
export const totalFixadores = GRUPOS_FIXADOR.reduce((n, g) => n + g.entradas.length, 0)

export const NOME_DO_TIPO: Record<TipoFixador, string> = {
  parafuso_sextavado: 'Parafuso sextavado',
  parafuso_flangeado: 'Parafuso flangeado',
  porca: 'Porca',
  porca_trava: 'Porca autotravante',
  arruela_lisa: 'Arruela lisa',
  arruela_pressao: 'Arruela de pressão',
  prisioneiro: 'Prisioneiro',
  presilha: 'Presilha',
}

/** "Parafuso sextavado 3/8-16 UNC × 25,4 mm". */
export function descricaoDoFixador(p: Pick<PontoFixacao, 'tipo' | 'rosca' | 'passo' | 'comprimento'>): string {
  const comp = p.comprimento !== undefined ? ` × ${String(Math.round(p.comprimento * 10) / 10).replace('.', ',')} mm` : ''
  return `${NOME_DO_TIPO[p.tipo]} ${nomeDaRosca(p.rosca, p.passo)}${comp}`
}

// ---------------------------------------------------------------- posição e envelope

/** Posição do fixador no referencial do carro (mm). */
export const posicaoNoCarro = (peca: Peca, p: PontoFixacao): [number, number, number] => [
  peca.geo.pos[0] + p.pos[0],
  peca.geo.pos[1] + p.pos[1],
  peca.geo.pos[2] + p.pos[2],
]

/** O assento do fixador está dentro (até `folga` mm) da caixa da malha: geo.envelope ou a forma de geo. */
export function dentroDoEnvelope(peca: Peca, p: PontoFixacao, folga = 1.5): boolean {
  const { geo } = peca
  const r = geo.rot ?? [0, 0, 0]
  const giro = new Quaternion().setFromEuler(new Euler((r[0] * Math.PI) / 180, (r[1] * Math.PI) / 180, (r[2] * Math.PI) / 180))
  // referencial local da forma: o deslocamento do ponto desfaz o giro de geo
  const q = new Vector3(...p.pos).applyQuaternion(giro.invert())
  if (geo.envelope) {
    const c = geo.envelope.centro ?? [0, 0, 0]
    return [0, 1, 2].every((i) => Math.abs(q.getComponent(i) - c[i]) <= geo.envelope!.dim[i] / 2 + folga)
  }
  if (geo.tipo === 'box') return [0, 1, 2].every((i) => Math.abs(q.getComponent(i)) <= geo.dim![i] / 2 + folga)
  if (geo.tipo === 'cyl') return Math.hypot(q.x, q.z) <= geo.r! + folga && Math.abs(q.y) <= geo.h! / 2 + folga
  return q.length() <= geo.r! + folga
}

/** Matriz local (m) de um ponto no quadro da peça: assento em pos, +y na normal. */
export function matrizDoPonto(p: PontoFixacao, destino = new Matrix4()): Matrix4 {
  const giro = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), new Vector3(...p.normal))
  return destino.compose(new Vector3(p.pos[0] * MM, p.pos[1] * MM, p.pos[2] * MM), giro, new Vector3(1, 1, 1))
}

// ---------------------------------------------------------------- desmontagem

/** Quanto o fixador se afasta (m) além da peça quando ela já foi afastada de DESLOC_CHEIO. */
export const AFASTAMENTO_EXTRA = 0.045
export const DESLOC_CHEIO = 0.12

/** Fator 0–1 do afastamento extra a partir de quanto a peça saiu do lugar (m). */
export const fatorDeAfastamento = (desloc: number) => Math.min(1, Math.max(0, desloc / DESLOC_CHEIO))

export const COR_ACABAMENTO = { zincado: '#c4cbd0', fosfatizado: '#33373b' } as const
export const COR_SELECIONADO = '#ffb000'
