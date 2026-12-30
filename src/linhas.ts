/**
 * Linhas: tubos, mangueiras, cabos e chicote (data/linhas.json, tools/lote16c.py). Funções puras: a curva suave pelos
 * pontos de passagem (Catmull-Rom centrípeta), o raio mínimo de curva, a geometria do tubo, as presilhas do 16b, o teste
 * de interferência (folga contra as caixas das peças, amostrada a cada 10 mm) e o fluxo de cada sistema.
 * Comprimentos em mm; as geometrias saem em metros, no referencial do carro.
 */
import {
  BufferGeometry,
  CatmullRomCurve3,
  CylinderGeometry,
  Euler,
  Matrix4,
  Quaternion,
  TorusGeometry,
  TubeGeometry,
  Vector3,
} from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import dados from '../data/linhas.json'
import malhas from '../data/linhas_malhas.json'
import { pecas, type Bocal, type Peca } from './data'
import { argolaDaPresilha } from './fixadores'

const MM = 1 / 1000
const RAD = Math.PI / 180

export type SistemaLinha =
  | 'freio'
  | 'combustivel'
  | 'arrefecimento'
  | 'aquecimento'
  | 'direcao_hidraulica'
  | 'ar_condicionado'
  | 'vacuo'
  | 'respiro'
  | 'cabos'
  | 'chicote'
export type TipoLinha = 'tubo_rigido' | 'mangueira' | 'cabo_aco' | 'chicote'
export type Ponto3 = [number, number, number]

export type PresilhaLinha = {
  /** de 0 a 1 do comprimento da linha */
  s: number
  /** peça em que a presilha está presa */
  peca: string
  /** do apoio para a linha (a argola fica desse lado) */
  n: Ponto3
  tipo: 'presilha'
  rosca: string
  pns?: string[]
  estimado?: boolean
}

/** Uma ponta da linha: a peça (ou componente de linha) e o bocal dela em que a linha começa ou termina; `bocal: null` nos cabos, fios e respiros. */
export type PontaLinha = { peca: string; bocal: string | null }

export type Fluxo = { tipo: string; circuito?: string; ramo?: string; sentido?: number }

/** O que prende uma ponta da linha no bocal (tools/gerar_bocais.py): d é o diâmetro abraçado, mm. */
export type TerminalLinha = { ponta: 'origem' | 'destino'; tipo: 'abracadeira' | 'porca_conexao'; d: number; pns?: string[]; estimado?: boolean }

export type Linha = {
  id: string
  nome: string
  sistema: SistemaLinha
  tipo: TipoLinha
  diametro_mm: number
  material: string | null
  cor: string
  /** "curva": a curva passa pelos pontos; "canto": os pontos são os cantos de um tubo dobrado com o raio mínimo */
  modo: 'curva' | 'canto'
  raio_min_mm: number
  origem: PontaLinha
  destino: PontaLinha
  pontos: Ponto3[]
  /** comprimento (mm) das guias retas das pontas, na direção do bocal: a ponta anda com a peça até aqui e depois solta (tools/gerar_bocais.py) */
  guia_mm?: number
  /** cantos do traçado entre as guias (a rota que o gerar_bocais.py usou) */
  miolo?: Ponto3[]
  fluxo: Fluxo
  presilhas: PresilhaLinha[]
  pn_gm: string[]
  estimado: boolean
  conectores: boolean
  terminais?: TerminalLinha[]
  /** peça do chassi cuja pose (flexível do freio) leva a linha inteira */
  segue?: string
  /** a primeira ponta é que está na peça que se mexe (o respiro do diferencial): a pose entra do primeiro ponto ao último, ao contrário */
  segue_invertido?: boolean
  /** expoente do peso da pose ao longo da linha (1 = linear; maior = o meio fica mais solto) */
  segue_expoente?: number
  /** peça 3D antiga que a linha substitui (some do 3D enquanto as linhas aparecem) */
  substitui?: string
  circuito?: string
  /** peças a ignorar no teste de folga (a caixa delas é folgada demais para a linha) */
  isenta?: string[]
  /** peças que a caixa das pontas envolve (a bomba dentro da caixa do bloco): fora da conta só nas pontas */
  pontas_em?: string[]
}

export type Componente = {
  nome: string
  sistema: SistemaLinha
  cor: string
  /** bocais (em mm, nos eixos do carro, relativos a geo.pos; o componente é só uma caixa ou cilindro) */
  bocais?: Bocal[]
  geo: { tipo: 'box' | 'cyl'; dim?: Ponto3; r?: number; h?: number; pos: Ponto3; rot?: Ponto3 }
}

export const linhas = dados.linhas as unknown as Linha[]
export const componentes = dados.componentes as unknown as Record<string, Componente>
export const FOLGA_MM = dados.folga_mm
export const AMOSTRA_MM = dados.amostra_mm
export const PONTA_MM = dados.ponta_mm
export const NAO_SE_APLICAM = dados.nao_se_aplicam as string[]
export const linhaPorId = new Map(linhas.map((l) => [l.id, l]))

export const SISTEMAS_LINHA: { id: SistemaLinha; nome: string; fluido: string }[] = [
  { id: 'freio', nome: 'Freio', fluido: '#2f80ed' },
  { id: 'combustivel', nome: 'Combustível', fluido: '#ffc400' },
  { id: 'arrefecimento', nome: 'Arrefecimento', fluido: '#39d98a' },
  { id: 'aquecimento', nome: 'Aquecimento', fluido: '#ff7a3d' },
  { id: 'direcao_hidraulica', nome: 'Direção hidráulica', fluido: '#ff4d4d' },
  { id: 'ar_condicionado', nome: 'Ar-condicionado', fluido: '#4dd0ff' },
  { id: 'vacuo', nome: 'Vácuo', fluido: '#c9b6ff' },
  { id: 'respiro', nome: 'Respiro', fluido: '#b0bec5' },
  { id: 'cabos', nome: 'Cabos', fluido: '#ffd54a' },
  { id: 'chicote', nome: 'Chicote', fluido: '#ffb000' },
]
export const nomeDoSistema = (id: SistemaLinha) => SISTEMAS_LINHA.find((s) => s.id === id)!.nome

/** Peças 3D e componentes de linha: o que uma ponta pode ser. */
export const idsDePeca = new Set([...pecas.map((p) => p.id), ...Object.keys(componentes)])
export const ehComponente = (id: string) => id in componentes

// ---------------------------------------------------------------- traçado

const V = (p: readonly number[]) => new Vector3(p[0], p[1], p[2])

const pecaPorId = new Map(pecas.map((p) => [p.id, p]))

export type BocalNoMundo = { pos: Vector3; dir: Vector3; bocal: Bocal }

/**
 * O bocal `bocal` da peça (ou componente de linha) `peca`, no referencial do carro (mm). Com `poses` (matrizes em mm, no
 * referencial do carro: a peça que a pose leva), na pose da peça. A "_d" já vem espelhada de data.ts.
 */
export function bocalNoMundo(peca: string, bocal: string, poses?: Map<string, Matrix4>): BocalNoMundo {
  const comp = componentes[peca]
  const dono = comp ?? pecaPorId.get(peca)
  const b = dono?.bocais?.find((x) => x.id === bocal)
  if (!dono || !b) throw new Error(`bocal ${peca}.${bocal} não existe`)
  const r = comp ? [0, 0, 0] : (dono.geo.rot ?? [0, 0, 0])
  const q = new Quaternion().setFromEuler(new Euler(r[0] * RAD, r[1] * RAD, r[2] * RAD))
  const pos = V(dono.geo.pos).add(V(b.pos).applyQuaternion(q))
  const dir = V(b.dir).applyQuaternion(q).normalize()
  const m = poses?.get(peca)
  if (m) {
    pos.applyMatrix4(m)
    dir.transformDirection(m)
  }
  return { pos, dir, bocal: b }
}

/** "peça.bocal" (ou só a peça), para os painéis. */
export const rotuloDaPonta = (p: PontaLinha) => (p.bocal ? `${p.peca}.${p.bocal}` : p.peca)

/**
 * A ponta da linha anda com a peça que a pose leva: os pontos das guias (a `guia_mm` de cada extremo) vão por inteiro com a
 * pose da peça e o resto da linha acompanha cada vez menos (a linha estica entre a peça que se moveu e a que ficou).
 */
function ancorar(l: Linha, pts: Vector3[], poses: Map<string, Matrix4>): Vector3[] {
  const guia = l.guia_mm ?? 60
  let saida = pts
  for (const lado of ['origem', 'destino'] as const) {
    const ponta = l[lado]
    const m = poses.get(ponta.peca)
    if (!m || !ponta.bocal) continue
    if (saida === pts) saida = pts.map((p) => p.clone())
    const ordem = lado === 'origem' ? saida.map((_, i) => i) : saida.map((_, i) => saida.length - 1 - i)
    let s = 0
    for (let k = 0; k < ordem.length; k++) {
      const i = ordem[k]
      if (k > 0) s += saida[i].distanceTo(saida[ordem[k - 1]])
      const w = Math.min(1, Math.max(0, 1 - Math.max(0, s - guia) / (2 * guia)))
      if (w > 0) saida[i] = saida[i].clone().lerp(saida[i].clone().applyMatrix4(m), w)
    }
  }
  return saida
}

/** Pontos de passagem (mm), já na pose `pose` (a matriz da peça que a linha acompanha), se houver; `poses`: outras peças fora do repouso. */
export function pontosDe(l: Linha, pose?: Matrix4, poses?: Map<string, Matrix4>): Vector3[] {
  const pts = pontosSeguindo(l, pose)
  return poses && poses.size ? ancorar(l, pts, poses) : pts
}

function pontosSeguindo(l: Linha, pose?: Matrix4): Vector3[] {
  // a mangueira que acompanha a roda fica presa na carroceria numa ponta e na roda na outra: a pose entra aos poucos
  // ao longo dela (peso 0 no primeiro ponto, 1 no último), e ela curva em vez de girar como uma vara
  const n = l.pontos.length - 1
  return l.pontos.map((p, i) => {
    const fixo = V(p)
    if (!pose) return fixo
    if (!l.segue) return fixo.applyMatrix4(pose)
    return fixo.clone().lerp(fixo.clone().applyMatrix4(pose), (l.segue_invertido ? 1 - i / n : i / n) ** (l.segue_expoente ?? 1))
  })
}

/**
 * Arredonda os cantos de um tubo dobrado: em cada canto, um arco de raio `raio` (menor, se os trechos vizinhos forem
 * curtos demais) tangente aos dois trechos. Devolve os pontos, retas e arcos, para a curva suave passar por eles.
 */
export function arredondarCantos(pts: Vector3[], raio: number): Vector3[] {
  if (pts.length < 3) return pts
  const out: Vector3[] = [pts[0]]
  for (let i = 1; i < pts.length - 1; i++) {
    const [a, p, b] = [pts[i - 1], pts[i], pts[i + 1]]
    const u = a.clone().sub(p)
    const v = b.clone().sub(p)
    const [lu, lv] = [u.length(), v.length()]
    if (lu < 1e-6 || lv < 1e-6) continue
    u.divideScalar(lu)
    v.divideScalar(lv)
    const theta = Math.acos(Math.min(1, Math.max(-1, u.dot(v)))) // ângulo entre os trechos
    if (theta > Math.PI - 1e-3 || theta < 1e-3) {
      out.push(p)
      continue
    }
    const tan = Math.tan(theta / 2)
    // o canto usa, no máximo, metade de cada trecho vizinho
    const t = Math.min(raio / tan, lu / 2, lv / 2)
    const r = t * tan
    const t1 = p.clone().addScaledVector(u, t)
    const t2 = p.clone().addScaledVector(v, t)
    const bis = u.clone().add(v).normalize()
    const centro = p.clone().addScaledVector(bis, r / Math.sin(theta / 2))
    const w1 = t1.clone().sub(centro)
    const w2 = t2.clone().sub(centro)
    const eixo = w1.clone().cross(w2).normalize()
    const varredura = Math.PI - theta
    const passos = Math.max(3, Math.ceil(varredura / (8 * RAD)))
    for (let k = 0; k <= passos; k++) {
      const q = new Quaternion().setFromAxisAngle(eixo, (varredura * k) / passos)
      out.push(centro.clone().add(w1.clone().applyQuaternion(q)))
    }
  }
  out.push(pts[pts.length - 1])
  // os trechos retos em passos parecidos com os do arco: a Catmull-Rom centrípeta não estoura o raio entre um reto longo e um arco
  const passo = Math.max(6, raio * 8 * RAD)
  const fino: Vector3[] = [out[0]]
  for (let i = 1; i < out.length; i++) {
    const n = Math.max(1, Math.ceil(out[i].distanceTo(out[i - 1]) / (2.5 * passo)))
    for (let k = 1; k <= n; k++) fino.push(out[i - 1].clone().lerp(out[i], k / n))
  }
  return fino
}

/** A curva (mm) da linha: Catmull-Rom centrípeta pelos pontos (ou pelos cantos arredondados). */
export function curvaDe(l: Linha, pose?: Matrix4, poses?: Map<string, Matrix4>): CatmullRomCurve3 {
  let pts = pontosDe(l, pose, poses)
  // a spline pelos pontos do arco fecha um pouco o raio: o arco leva 15 % de folga
  if (l.modo === 'canto') pts = arredondarCantos(pts, l.raio_min_mm * 1.3)
  return new CatmullRomCurve3(pts, false, 'centripetal')
}

export type Analise = { comprimento: number; raioMin: number; amostras: Vector3[] }

/** Raio de curvatura (mm) de três pontos seguidos: o do círculo que passa por eles. */
function raioDe(a: Vector3, b: Vector3, c: Vector3): number {
  const ab = b.distanceTo(a)
  const bc = c.distanceTo(b)
  const ca = a.distanceTo(c)
  const dobro = new Vector3().subVectors(b, a).cross(new Vector3().subVectors(c, a)).length() // 2 × a área
  return dobro < 1e-9 ? Infinity : (ab * bc * ca) / (2 * dobro)
}

/** Comprimento, raio mínimo de curva e pontos a cada `passo` mm ao longo da curva. */
export function analisar(curva: CatmullRomCurve3, passo = AMOSTRA_MM): Analise {
  const comprimento = curva.getLength()
  const fino = curva.getSpacedPoints(Math.max(8, Math.ceil(comprimento / 4)))
  let raioMin = Infinity
  for (let i = 1; i < fino.length - 1; i++) raioMin = Math.min(raioMin, raioDe(fino[i - 1], fino[i], fino[i + 1]))
  const n = Math.max(1, Math.ceil(comprimento / passo))
  return { comprimento, raioMin, amostras: curva.getSpacedPoints(n) }
}

export type Aviso = { linha: string; raioMm: number; minimoMm: number }

/** Linhas cujo raio mínimo de curva não cabe no traçado (com 5 % de tolerância da amostragem). */
export function avisosDeRaio(lista: Linha[] = linhas): Aviso[] {
  return lista.flatMap((l) => {
    const { raioMin } = analisar(curvaDe(l))
    return raioMin < l.raio_min_mm * 0.95 ? [{ linha: l.id, raioMm: raioMin, minimoMm: l.raio_min_mm }] : []
  })
}

// ---------------------------------------------------------------- geometria

/** Segmentos ao longo do comprimento (uma volta a cada 12 mm, de 6 a 320) e em volta do tubo. */
export const segmentosDe = (comprimentoMm: number) => Math.min(320, Math.max(6, Math.ceil(comprimentoMm / 12)))
export const lados = (d: number) => (d >= 14 ? 10 : d >= 7 ? 8 : 6)

const Y = new Vector3(0, 1, 0)

/** Tubo da linha, em metros; o `comprimento` (mm) escala as UVs do fluxo. */
export function geometriaDoTubo(l: Linha, pose?: Matrix4, segmentos?: number, poses?: Map<string, Matrix4>): { geometria: TubeGeometry; comprimento: number } {
  const mm = curvaDe(l, pose, poses)
  const comprimento = mm.getLength()
  const m = new CatmullRomCurve3(mm.points.map((p) => p.clone().multiplyScalar(MM)), false, 'centripetal')
  const geometria = new TubeGeometry(m, segmentos ?? segmentosDe(comprimento), (l.diametro_mm / 2) * MM, lados(l.diametro_mm), false)
  return { geometria, comprimento }
}

/** Conectores nas pontas (porca de flare, virola) e abraçadeiras nas mangueiras, em metros. */
export function geometriaDosConectores(l: Linha, pose?: Matrix4): BufferGeometry | null {
  if (!l.conectores) return null
  const curva = curvaDe(l, pose)
  const comprimento = curva.getLength()
  const d = l.diametro_mm
  const partes: BufferGeometry[] = []
  const nas = (u: number, g: BufferGeometry) => {
    const ponto = curva.getPointAt(u)
    const q = new Quaternion().setFromUnitVectors(Y, curva.getTangentAt(u).normalize())
    g.applyMatrix4(new Matrix4().compose(ponto, q, new Vector3(1, 1, 1)))
    partes.push(g)
  }
  const comp = Math.min(comprimento / 4, l.tipo === 'mangueira' ? 1.6 * d : 1.1 * d + 4)
  const largura = (l.tipo === 'mangueira' ? 1.22 : 1.7) * d
  const lados6 = l.tipo === 'mangueira' ? 14 : 6
  for (const [u, sentido] of [[0, 1], [1, -1]] as const) {
    if (l.terminais?.some((t) => t.ponta === (u ? 'destino' : 'origem'))) continue
    const g = new CylinderGeometry(largura / 2, largura / 2, comp, lados6, 1)
    g.translate(0, (sentido * comp) / 2, 0)
    nas(u, g)
    if (l.tipo === 'mangueira' && d >= 10) {
      const anel = new TorusGeometry(largura / 2 + 0.6, 1.2, 6, 16)
      anel.rotateX(Math.PI / 2)
      anel.translate(0, sentido * comp * 0.55, 0)
      nas(u, anel)
    }
  }
  if (!partes.length) return null
  for (const g of partes) g.scale(MM, MM, MM)
  // as matrizes já levaram as partes (em mm) ao lugar: a escala em metros vem depois, só dos vértices
  return mergeGeometries(partes.map((g) => g.toNonIndexed()))
}

/** As bocas das mangueiras: a borracha esticada sobre a espiga, no diâmetro do bocal (em metros, na cor da linha). */
export function geometriaDasBocas(l: Linha, pose?: Matrix4): BufferGeometry | null {
  const partes = terminaisDe(l, pose)
    .filter((t) => t.terminal.tipo === 'abracadeira')
    .map((t) => {
      const g = new CylinderGeometry((t.terminal.d / 2 + 0.2) * MM, (t.terminal.d / 2 + 0.2) * MM, t.comprimentoDaBoca * MM, 18, 1, true)
      g.applyMatrix4(new Matrix4().compose(t.meio.clone().multiplyScalar(MM), new Quaternion().setFromUnitVectors(Y, t.tangente), new Vector3(1, 1, 1)))
      return g
    })
  return partes.length ? mergeGeometries(partes) : null
}

// ---------------------------------------------------------------- abraçadeiras e porcas das pontas

export type TerminalPosto = {
  linha: string
  terminal: TerminalLinha
  /** centro da abraçadeira ou da porca (mm) e a direção da linha ali */
  ponto: Vector3
  tangente: Vector3
  /** centro e comprimento (mm) da boca da mangueira que cobre a espiga */
  meio: Vector3
  comprimentoDaBoca: number
  /** matriz em metros: y ao longo da linha, z para cima (o parafuso da abraçadeira fica por cima) */
  matriz: Matrix4
}

export const larguraDaAbracadeira = (d: number) => Math.min(14, Math.max(7, 0.32 * d))
export const comprimentoDaPorca = (d: number) => d + 3

export function terminaisDe(l: Linha, pose?: Matrix4): TerminalPosto[] {
  if (!l.terminais?.length) return []
  const curva = curvaDe(l, pose)
  const total = curva.getLength()
  return l.terminais.map((terminal) => {
    const fim = terminal.ponta === 'destino'
    const boca = Math.min(total / 3, 1.2 * terminal.d + 6)
    const s =
      terminal.tipo === 'abracadeira'
        ? Math.min(boca * 0.6, boca - larguraDaAbracadeira(terminal.d) / 2)
        : Math.min(total / 4, comprimentoDaPorca(terminal.d) / 2)
    const u = (x: number) => (fim ? 1 - x / total : x / total)
    const ponto = curva.getPointAt(u(s))
    const tangente = curva.getTangentAt(u(s)).normalize()
    const cima = Math.abs(tangente.y) < 0.95 ? new Vector3(0, 1, 0) : new Vector3(1, 0, 0)
    const z = cima.addScaledVector(tangente, -cima.dot(tangente)).normalize()
    const matriz = new Matrix4().makeBasis(tangente.clone().cross(z), tangente, z).setPosition(ponto.clone().multiplyScalar(MM))
    return { linha: l.id, terminal, ponto, tangente, meio: curva.getPointAt(u(boca / 2)), comprimentoDaBoca: boca, matriz }
  })
}

// ---------------------------------------------------------------- presilhas

export type PresilhaPosta = { linha: string; indice: number; presilha: PresilhaLinha; ponto: Vector3; tangente: Vector3; matriz: Matrix4 }

/** Onde cada presilha da linha fica: o assento a `altura` do eixo do tubo, contra o apoio. Matrizes em metros. */
export function presilhasDe(l: Linha, pose?: Matrix4): PresilhaPosta[] {
  if (!l.presilhas.length) return []
  const curva = curvaDe(l, pose)
  return l.presilhas.map((presilha, indice) => {
    const ponto = curva.getPointAt(presilha.s)
    const tangente = curva.getTangentAt(presilha.s).normalize()
    const y = V(presilha.n).normalize()
    // z: a direção do tubo, sem a parte ao longo da normal
    let z = tangente.clone().addScaledVector(y, -tangente.dot(y))
    if (z.lengthSq() < 1e-6) z = Math.abs(y.x) < 0.9 ? new Vector3(1, 0, 0) : new Vector3(0, 0, 1)
    z.normalize()
    const x = y.clone().cross(z)
    const { altura } = argolaDaPresilha(presilha.rosca, l.diametro_mm)
    const assento = ponto.clone().addScaledVector(y, -altura)
    const m = new Matrix4().makeBasis(x, y, z).setPosition(assento.multiplyScalar(MM))
    return { linha: l.id, indice, presilha, ponto, tangente, matriz: m }
  })
}

// ---------------------------------------------------------------- obstáculos e folga

/** Peças que não são obstáculo: a carroceria (as linhas correm dentro das caixas delas), o que é fio ou tubo, e as internas. */
const NAO_E_OBSTACULO =
  /^(monobloco|assoalho|assoalho_tras|longarina_[ed]|chicote_|cabo|tubo_freio|flexivel|mangueiras|pistao_|biela_|dist_|alt_|partida_|carb_|valvulas_|molas_valvulas|balancins|tuchos|varetas|arvore_comando|engrenagem|velas|virabrequim|sangrador|sapata_|mola_retorno|coifa_|regulador_freio|espelho_freio|pastilha_|pinos_guia|haste_|setor_|sincronizador|trem_|eixo_|rolamento|planetaria|satelite|pinhao|disco_pressao|diafragma|disco_embreagem|interruptor|luz_|pisca|farol|lanterna|buzina|rele_|comutador|chave_|botao|acendedor|boia_|bulbo|cardan|defletor_|correia_|bucha_|isolador_|batente_|junta_flange|cinta_|bracadeira_u|suspensor_|tampa_radiador|tampa_combustivel|caixa_evaporador|suporte_condensador|suporte_radiador|suporte_compressor|suporte_bomba|gargalo_|conector_|passa_fio_|marca_fusivel_|mangueira_lavador|esguicho_|atuador_|pino_interruptor|tampa_caixa_fusiveis|suporte_reles|manivela_limpador|liame_limpador|mancal_limpador|braco_limpador|palheta_limpador)/

export type Obstaculo = {
  id: string
  centro: Vector3
  q: Quaternion
  /** meia-medida local (caixa) ou null (cilindro) */
  meia: Vector3 | null
  r: number
  meiaAltura: number
  /** peça longa ou diagonal: a malha como uma cadeia de cápsulas (tools/lote16c_malhas.mjs), no lugar da caixa */
  capsulas?: { a: Vector3; b: Vector3; r: number }[]
}

type Cadeia = { eixo: number[]; cadeia: { centro: number[]; raio: number; meia: number }[] }
const CAPSULAS = malhas.pecas as unknown as Record<string, Cadeia>

function capsulasDe(id: string) {
  const c = CAPSULAS[id]
  if (!c) return undefined
  const eixo = V(c.eixo)
  return c.cadeia.map(({ centro, raio, meia }) => ({ a: V(centro).addScaledVector(eixo, -meia), b: V(centro).addScaledVector(eixo, meia), r: raio }))
}

/** Forma que o teste usa: a caixa do envelope, ou a forma de geo (o cilindro de verdade, sem caixa em volta). */
export function obstaculoDe(p: Peca | Componente, id: string): Obstaculo {
  const { geo } = p
  const capsulas = capsulasDe(id)
  if (capsulas) return { id, centro: new Vector3(), q: new Quaternion(), meia: null, r: 0, meiaAltura: 0, capsulas }
  const rot = geo.rot ?? [0, 0, 0]
  const q = new Quaternion().setFromEuler(new Euler(rot[0] * RAD, rot[1] * RAD, rot[2] * RAD))
  const envelope = 'envelope' in geo ? geo.envelope : undefined
  const pos = V(geo.pos)
  if (envelope) {
    const c = V(envelope.centro ?? [0, 0, 0]).applyQuaternion(q)
    return { id, centro: pos.add(c), q, meia: V(envelope.dim).multiplyScalar(0.5), r: 0, meiaAltura: 0 }
  }
  if (geo.tipo === 'box') return { id, centro: pos, q, meia: V(geo.dim!).multiplyScalar(0.5), r: 0, meiaAltura: 0 }
  return { id, centro: pos, q, meia: null, r: geo.r!, meiaAltura: (geo.h ?? 2 * geo.r!) / 2 }
}

/** Obstáculos de cilindro de verdade, no lugar da caixa do envelope (que cobre o diferencial junto). */
const FORMA_DO_CILINDRO = new Set(['carcaca_eixo'])

/** O lado direito de uma peça "_e": a mesma forma refletida em z (o envelope de geo não leva o espelho). */
export function espelharObstaculo(o: Obstaculo, id: string): Obstaculo {
  const z = (v: Vector3) => new Vector3(v.x, v.y, -v.z)
  return {
    ...o,
    id,
    centro: z(o.centro),
    q: new Quaternion(-o.q.x, -o.q.y, o.q.z, o.q.w),
    capsulas: o.capsulas?.map((c) => ({ ...c, a: z(c.a), b: z(c.b) })),
  }
}

export function obstaculosDoCarro(): Obstaculo[] {
  const porId = new Map(pecas.map((p) => [p.id, p]))
  return pecas
    .filter((p) => p.sistema !== 'estrutura' || p.id === 'tanque' || p.id === 'travessa_diant')
    .filter((p) => p.sistema !== 'chicote' && p.sistema !== 'rodas' && p.sistema !== 'carroceria' && p.sistema !== 'acabamento' && p.sistema !== 'interior' && !NAO_E_OBSTACULO.test(p.id))
    .map((p) => {
      // a "_d" (espelhada em parts.json só em pos e rot) é a "_e" refletida
      const gemea = p.id.endsWith('_d') ? porId.get(p.id.slice(0, -2) + '_e') : undefined
      if (gemea && gemea.espelhar !== false) return espelharObstaculo(obstaculoDe(gemea, gemea.id), p.id)
      return obstaculoDe(FORMA_DO_CILINDRO.has(p.id) ? { ...p, geo: { ...p.geo, envelope: undefined } } : p, p.id)
    })
}

/** Os componentes de linha também são obstáculos das outras linhas. */
export const obstaculosDosComponentes = (): Obstaculo[] => Object.entries(componentes).map(([id, c]) => obstaculoDe(c, id))

/** A mesma peça numa pose do chassi (matriz em mm; a escala das molas e amortecedores não conta). */
export function moverObstaculo(o: Obstaculo, m: Matrix4): Obstaculo {
  if (o.capsulas) return { ...o, capsulas: o.capsulas.map((c) => ({ ...c, a: c.a.clone().applyMatrix4(m), b: c.b.clone().applyMatrix4(m) })) }
  const centro = o.centro.clone().applyMatrix4(m)
  const giro = new Quaternion().setFromRotationMatrix(new Matrix4().extractRotation(m))
  return { ...o, centro, q: giro.multiply(o.q) }
}

const local = new Vector3()
const ab3 = new Vector3()
const inv = new Quaternion()
/** Distância (mm) de um ponto à superfície do obstáculo; negativa dentro dele. */
export function distanciaAo(o: Obstaculo, p: Vector3): number {
  if (o.capsulas) {
    let d = Infinity
    for (const c of o.capsulas) {
      const ab = ab3.subVectors(c.b, c.a)
      const t = Math.min(1, Math.max(0, local.subVectors(p, c.a).dot(ab) / (ab.lengthSq() || 1)))
      d = Math.min(d, local.copy(c.a).addScaledVector(ab, t).distanceTo(p) - c.r)
    }
    return d
  }
  local.copy(p).sub(o.centro).applyQuaternion(inv.copy(o.q).invert())
  if (o.meia) {
    const [qx, qy, qz] = [Math.abs(local.x) - o.meia.x, Math.abs(local.y) - o.meia.y, Math.abs(local.z) - o.meia.z]
    const fora = Math.hypot(Math.max(qx, 0), Math.max(qy, 0), Math.max(qz, 0))
    return fora + Math.min(Math.max(qx, qy, qz), 0)
  }
  const dr = Math.hypot(local.x, local.z) - o.r
  const da = Math.abs(local.y) - o.meiaAltura
  return dr > 0 && da > 0 ? Math.hypot(dr, da) : Math.max(dr, da)
}

export type Violacao = { linha: string; peca: string; folgaMm: number; ponto: Ponto3; caso?: string }
export type ResultadoFolga = { minimaMm: number; violacoes: Violacao[] }

/**
 * Folga entre a linha e as caixas das peças, a cada AMOSTRA_MM ao longo da curva. Fora da conta: as pontas (a
 * PONTA_MM de cada extremo) em relação às peças de origem e destino, e o trecho a PONTA_MM de cada presilha em relação
 * à peça onde ela está presa. `poses` leva a linha (se ela acompanha uma peça do chassi) e as peças móveis à pose.
 */
export function folgaDaLinha(l: Linha, obstaculos: Obstaculo[], poses?: Map<string, Matrix4>, caso?: string): ResultadoFolga {
  let minima = Infinity
  const piores = new Map<string, Violacao>()
  for (const a of amostrasDeFolga(l, obstaculos, poses)) {
    minima = Math.min(minima, a.folgaMm)
    if (a.folgaMm < FOLGA_MM) {
      const antes = piores.get(a.peca)
      if (!antes || a.folgaMm < antes.folgaMm)
        piores.set(a.peca, { linha: l.id, peca: a.peca, folgaMm: a.folgaMm, ponto: [a.ponto.x, a.ponto.y, a.ponto.z].map((v) => Math.round(v)) as Ponto3, caso })
    }
  }
  return { minimaMm: minima, violacoes: [...piores.values()] }
}

export type AmostraFolga = { ponto: Vector3; peca: string; folgaMm: number; s: number }

/** A folga mais apertada em cada amostra da curva (uma entrada por amostra com algum obstáculo em conta). */
export function* amostrasDeFolga(l: Linha, obstaculos: Obstaculo[], poses?: Map<string, Matrix4>): Generator<AmostraFolga> {
  const { comprimento, amostras } = analisar(curvaDe(l, l.segue ? poses?.get(l.segue) : undefined, poses))
  const raio = l.diametro_mm / 2
  const isentas = new Set([l.origem.peca, l.destino.peca, l.substitui, ...(l.pontas_em ?? [])])
  const presas = l.presilhas.map((p) => ({ ...p, mm: p.s * comprimento }))
  const lista = poses ? obstaculos.map((o) => (poses.has(o.id) ? moverObstaculo(o, poses.get(o.id)!) : o)) : obstaculos
  const fora = new Set(l.isenta ?? [])
  for (let k = 0; k < amostras.length; k++) {
    const p = amostras[k]
    const s = (comprimento * k) / Math.max(1, amostras.length - 1)
    const naPonta = s < PONTA_MM || comprimento - s < PONTA_MM
    let pior: AmostraFolga | undefined
    for (const o of lista) {
      if (o.id === l.substitui || o.id === l.id || fora.has(o.id)) continue
      if (naPonta && isentas.has(o.id)) continue
      if (presas.some((c) => c.peca === o.id && Math.abs(c.mm - s) < PONTA_MM)) continue
      const folga = distanciaAo(o, p) - raio
      if (!pior || folga < pior.folgaMm) pior = { ponto: p, peca: o.id, folgaMm: folga, s }
    }
    if (pior) yield pior
  }
}

/**
 * Menor distância entre duas linhas (mm, de eixo a eixo, menos os dois raios): negativa = elas se atravessam. As pontas
 * (PONTA_MM de cada extremo) ficam de fora: é onde as linhas se encontram nas peças e nas junções.
 */
export function folgaEntreLinhas(a: Linha, b: Linha): number {
  const miolo = (l: Linha) => {
    const { comprimento, amostras } = analisar(curvaDe(l), 12)
    return amostras.filter((_, k) => {
      const s = (comprimento * k) / Math.max(1, amostras.length - 1)
      return s >= PONTA_MM && comprimento - s >= PONTA_MM
    })
  }
  const pa = miolo(a)
  const pb = miolo(b)
  let min = Infinity
  for (const p of pa) for (const q of pb) min = Math.min(min, p.distanceTo(q))
  return min - (a.diametro_mm + b.diametro_mm) / 2
}

/** Forma (caixa, cilindro ou cápsulas) de qualquer peça 3D ou componente de linha, na posição de repouso. */
export function formaDaPeca(id: string): Obstaculo | undefined {
  const c = componentes[id]
  if (c) return obstaculoDe(c, id)
  const p = pecas.find((x) => x.id === id)
  if (!p) return undefined
  const gemea = id.endsWith('_d') ? pecas.find((x) => x.id === id.slice(0, -2) + '_e') : undefined
  return gemea && gemea.espelhar !== false ? espelharObstaculo(obstaculoDe(gemea, gemea.id), id) : obstaculoDe(p, id)
}

// ---------------------------------------------------------------- fluxo

/** Temperatura estimada do líquido de arrefecimento e abertura da válvula termostática (estimativa didática). */
export const TERMOSTATO = { abre: 82, aberta: 94, ambiente: 25, alvo: 90 }
export const aberturaTermostato = (t: number) => Math.min(1, Math.max(0, (t - TERMOSTATO.abre) / (TERMOSTATO.aberta - TERMOSTATO.abre)))

/** Um passo (s) da temperatura: o motor esquenta o líquido; o termostato aberto leva calor ao radiador. */
export function passoTemperatura(t: number, dt: number, girando: boolean, rpmFracao: number): number {
  const calor = girando ? 0.9 * (0.55 + 0.9 * rpmFracao) : 0
  const perda = 0.012 * (t - TERMOSTATO.ambiente) + aberturaTermostato(t) * 0.075 * (t - 55)
  return Math.max(TERMOSTATO.ambiente, t + dt * (calor - perda))
}

export type EstadoFluxo = {
  /** pressão em cada circuito do freio (bar) e a pressão máxima */
  freio: { dianteiro: number; traseiro: number; maxima: number; falha: 'dianteiro' | 'traseiro' | null }
  girando: boolean
  /** rotação do motor (rpm, a da demonstração já na escala) e o fundo de escala */
  rpm: number
  rpmMax: number
  temperatura: number
  compressor: boolean
  /** volante, de -1 a 1 do batente */
  volante: number
  acelerador: number
  afogador: number
  /** 0 a 1 do curso do pedal da embreagem */
  embreagem: number
  /** modo Circuitos: circuito aberto e fios com corrente nele */
  circuito: string | null
  energizado: boolean
}

export const ESTADO_PARADO: EstadoFluxo = {
  freio: { dianteiro: 0, traseiro: 0, maxima: 1, falha: null },
  girando: false, rpm: 0, rpmMax: 4500, temperatura: TERMOSTATO.ambiente, compressor: false,
  volante: 0, acelerador: 0, afogador: 0, embreagem: 0, circuito: null, energizado: false,
}

export type FluxoAgora = {
  /** 0 a 1: brilho do fluido */
  intensidade: number
  /** mm/s ao longo da linha, da origem ao destino (negativo = do destino para a origem) */
  velocidade: number
  /** deslocamento fixo (mm) no lugar do avanço no tempo: cabos que correm com o comando */
  fase?: number
  /** cor do fluido, quando muda com o estado (freio) */
  cor?: string
}

const lim = (v: number) => Math.min(1, Math.max(0, v))
const V_MAX = 420 // mm/s

/** Como o fluido anda na linha, no estado dado: o mesmo modelo em todos os modos. */
export function fluxoDaLinha(l: Linha, e: EstadoFluxo): FluxoAgora {
  const f = l.fluxo
  const sentido = f.sentido ?? 1
  const rot = e.girando ? lim(e.rpm / e.rpmMax) : 0
  const parado: FluxoAgora = { intensidade: 0, velocidade: 0 }
  switch (f.tipo) {
    case 'freio': {
      const c = f.circuito as 'dianteiro' | 'traseiro'
      const p = e.freio[c]
      const i = lim(p / e.freio.maxima)
      return { intensidade: e.freio.falha === c ? 0 : i, velocidade: 0.8 * V_MAX * i * sentido, cor: undefined }
    }
    case 'combustivel': {
      // a bomba mecânica puxa na rotação do motor; o retorno leva o que o carburador não gastou
      const i = e.girando ? 0.25 + 0.75 * rot : 0
      return { intensidade: i, velocidade: V_MAX * i * (sentido === -1 ? 0.45 : 0.8) }
    }
    case 'arref': {
      const aberto = aberturaTermostato(e.temperatura)
      const bomba = e.girando ? 0.2 + 0.8 * rot : 0
      if (f.ramo === 'bypass') return { intensidade: bomba * (1 - 0.85 * aberto), velocidade: V_MAX * bomba * (1 - 0.85 * aberto) }
      if (f.ramo === 'reservatorio') return { intensidade: bomba * aberto * 0.5, velocidade: 0.3 * V_MAX * bomba * aberto }
      const i = bomba * aberto
      // as duas mangueiras vão da origem ao destino no sentido do líquido: a superior (termostato -> radiador) e a inferior (radiador -> bomba)
      return { intensidade: i, velocidade: V_MAX * i }
    }
    case 'aquec': {
      // a válvula do aquecedor fica aberta: o líquido do bloco circula pela bomba, quente com o motor aquecido
      const i = (e.girando ? 0.25 + 0.75 * rot : 0) * lim((e.temperatura - 40) / 40)
      return { intensidade: i, velocidade: 0.7 * V_MAX * i }
    }
    case 'direcao': {
      // a bomba gira com o motor; a pressão sobe com o esforço do volante
      const esforco = Math.abs(e.volante)
      const base = e.girando ? 0.2 + 0.8 * rot : 0
      if (f.ramo === 'pressao') return { intensidade: base * (0.25 + 0.75 * esforco), velocidade: V_MAX * base * (0.3 + 0.7 * esforco) }
      // retorno (caixa -> reservatório) e sucção (reservatório -> bomba) também correm da origem ao destino
      return { intensidade: base * (0.3 + 0.7 * esforco), velocidade: V_MAX * base * (0.3 + 0.7 * esforco) }
    }
    case 'ac': {
      // só com o compressor ligado (e o motor girando a correia): descarga e líquido saem dele, a sucção volta
      const i = e.compressor && e.girando ? 0.35 + 0.65 * rot : 0
      return { intensidade: i, velocidade: 0.9 * V_MAX * i }
    }
    case 'vacuo': {
      // o vácuo do coletor é maior na marcha lenta e some com o acelerador a fundo
      const vac = e.girando ? 1 - 0.8 * e.acelerador : 0
      if (f.ramo === 'servo') return { intensidade: vac * 0.7 + lim(e.freio.dianteiro / e.freio.maxima) * 0.3, velocidade: 0.5 * V_MAX * vac }
      if (f.ramo === 'avanco') return { intensidade: vac * e.acelerador * 1.2, velocidade: -0.5 * V_MAX * vac * e.acelerador }
      return { intensidade: vac * (e.compressor ? 1 : 0.15), velocidade: -0.4 * V_MAX * vac * (e.compressor ? 1 : 0) }
    }
    case 'respiro': {
      const i = e.girando ? 0.2 + 0.8 * rot : 0
      return { intensidade: i * 0.6, velocidade: 0.5 * V_MAX * i }
    }
    case 'cabo': {
      // o cabo interno corre dentro da capa com o comando (acelerador, afogador, embreagem)
      const curso = f.ramo === 'acelerador' ? e.acelerador : f.ramo === 'afogador' ? e.afogador : f.ramo === 'embreagem' ? e.embreagem : 0
      return curso > 0.01 ? { intensidade: 0.35 + 0.65 * curso, velocidade: 0, fase: curso * 260 } : parado
    }
    case 'chicote': {
      if (e.circuito !== f.circuito) return parado
      return e.energizado ? { intensidade: 1, velocidade: V_MAX } : { intensidade: 0.35, velocidade: 0 }
    }
  }
  return parado
}

// ---------------------------------------------------------------- totais

export type ResumoSistema = { sistema: SistemaLinha; linhas: number; comprimentoMm: number }

export function resumoPorSistema(lista: Linha[] = linhas): ResumoSistema[] {
  return SISTEMAS_LINHA.map(({ id }) => {
    const doSistema = lista.filter((l) => l.sistema === id)
    return { sistema: id, linhas: doSistema.length, comprimentoMm: doSistema.reduce((n, l) => n + curvaDe(l).getLength(), 0) }
  })
}

/** Números GM que as linhas ligam: o da linha e o das presilhas. */
export const pnsDasLinhas = (lista: Linha[] = linhas) => ({
  pecas: [...new Set(lista.flatMap((l) => l.pn_gm))],
  presilhas: [...new Set(lista.flatMap((l) => l.presilhas.flatMap((p) => p.pns ?? [])))],
})
