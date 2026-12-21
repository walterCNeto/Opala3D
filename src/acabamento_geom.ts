/**
 * Geometria procedural do acabamento externo (lote 18): vidros, borrachas, frisos, lanternas, para-choques e o resto.
 * Funções puras sobre os dados de data/acabamento.json e data/acabamento_malhas.json. O navegador (ProceduralPeca.tsx) e a
 * exportação para a verificação de interferências (tools/lote18_exportar.mjs) usam este MESMO módulo, então o que se confere
 * é o que se vê. Só depende do three; os imports são relativos e sem enum, para o node (type stripping) rodar o arquivo.
 *
 * Entrada em mm no referencial do carro (x frente, y cima, +z direita), do lado E; o D é o espelho exato (z -> -z).
 * Saída em metros, uma BufferGeometry por material.
 */
import { BufferGeometry, Float32BufferAttribute, ShapeUtils, Vector2 } from 'three'

export type V3 = [number, number, number]

export type Malha = { v: number[][]; t: number[][] }
export type Malhas = {
  vidros: Record<string, Malha>
  contornos: Record<string, number[][]>
  ancoras: Record<string, { p: V3; n: V3 }>
}

/** Nome do material: a cor e o brilho de cada um estão em ProceduralPeca.tsx. */
export type NomeMaterial =
  | 'vidro' | 'borracha' | 'cromo' | 'pintura' | 'cinza' | 'plastico' | 'metal'
  | 'lente_clara' | 'lente_ambar' | 'lente_vermelha' | 'lente_branca' | 'refletor' | 'lampada'
  // interior (lote 19)
  | 'tecido' | 'vinil' | 'carpete' | 'forro' | 'cinto' | 'mostrador' | 'ponteiro' | 'marca' | 'lente_verde' | 'lente_azul'
  // mecânica (lote 20)
  | 'aluminio' | 'ferro' | 'latao' | 'translucido'
  // elétrica (lote 21); "fio_<código>" é a cor do fio no data/eletrica21_cfg.json
  | 'etiqueta' | 'filete' | 'carbonizado' | 'conector' | 'rele' | 'agua' | `fio_${string}`

/** Caminho de uma varredura: um contorno pelo nome (data/acabamento_malhas.json), pontos, ou uma elipse. */
export type Caminho =
  | { ref: string; fechado?: boolean }
  | { pontos: number[][]; fechado?: boolean }
  | { elipse: { c: V3; semi: [number, number]; plano: 'x' | 'y' | 'z'; n?: number } }

/** `g`: grupo da primitiva (a máquina de vidro move o grupo "carro" com o vidro). */
export type Prim = (
  | { p: 'caixa'; c: V3; d: V3; r?: V3; m: NomeMaterial }
  | { p: 'cil'; a: V3; b: V3; r: number; r2?: number; ri?: number; seg?: number; m: NomeMaterial }
  | { p: 'esfera'; c: V3; r: number; esc?: V3; m: NomeMaterial }
  | { p: 'rev'; a: V3; eixo: V3; perfil: number[][]; seg?: number; m: NomeMaterial }
  | { p: 'ext'; plano: 'xy' | 'yz' | 'xz'; poly: number[][]; c: V3; h: number; m: NomeMaterial }
  | { p: 'varrer'; caminho: Caminho; secao: string; esc?: number; u0?: number; v0?: number; lado?: 1 | -1; normal?: V3; trecho?: [number, number]; m: NomeMaterial }
  | { p: 'vidro'; fonte: string; esp: number; m: NomeMaterial }
  | { p: 'texto'; texto: string; c: V3; alt: number; plano: 'yz' | 'xy'; sentido?: 1 | -1; relevo: number; m: NomeMaterial }
  /** Cinta (cinto de segurança): fita de `larg` x `esp` mm ao longo dos pontos; a largura corre na direção `lat` (padrão z). */
  | { p: 'faixa'; pontos: number[][]; larg: number; esp: number; lat?: V3; m: NomeMaterial }
  /** Superfície com espessura sobre uma grade (x, z) de alturas y (forro do teto); `y[i][k]` é o topo em (x[i], z[k]). */
  | { p: 'grade'; x: number[]; z: number[]; y: number[][]; esp: number; m: NomeMaterial }
) & { g?: string }

/**
 * Animação de um grupo de primitivas (campo `g`): uma lista de transformações aplicadas em ordem (a primeira é a mais interna).
 * O valor de cada `fonte` vem de src/interior.ts (0 a 1 na maior parte). `rot` gira em torno do eixo que passa por `c`, de
 * `de` graus (fonte = 0) a `ate` (fonte = 1); `desl` anda de `de` a `ate` (mm). `luz`: o grupo acende (emissivo) quando a
 * fonte passa de 0,5.
 */
export type Transf = {
  fonte: string
  rot?: { c: V3; eixo: V3; de: number; ate: number }
  desl?: { de: V3; ate: V3 }
}
export type Anim = { transf?: Transf[]; luz?: { fonte: string; cor: string; forca?: number } }

export type Forma = {
  prims: Prim[]
  /** animações por grupo (interior, lote 19) */
  anim?: Record<string, Anim>
  /** vidro de porta: deslocamento (mm) com o vidro todo abaixado, dentro da porta */
  curso?: V3
}

export type ParteGeo = { material: NomeMaterial; geometria: BufferGeometry; grupo: string }

const MM = 0.001

// ------------------------------------------------------------------ álgebra mínima

const sub = (a: number[], b: number[]): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const add = (a: number[], b: number[]): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
const mul = (a: number[], k: number): V3 => [a[0] * k, a[1] * k, a[2] * k]
const dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const cruz = (a: number[], b: number[]): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const norma = (a: number[]) => Math.hypot(a[0], a[1], a[2])
const unit = (a: number[]): V3 => {
  const n = norma(a) || 1
  return [a[0] / n, a[1] / n, a[2] / n]
}
const RAD = Math.PI / 180

/** Rotação XYZ (graus) de um ponto. */
function girar(p: number[], r: number[]): V3 {
  let [x, y, z] = p
  const [rx, ry, rz] = r.map((g) => g * RAD)
  let c = Math.cos(rx), s = Math.sin(rx)
  ;[y, z] = [y * c - z * s, y * s + z * c]
  c = Math.cos(ry)
  s = Math.sin(ry)
  ;[x, z] = [x * c + z * s, -x * s + z * c]
  c = Math.cos(rz)
  s = Math.sin(rz)
  ;[x, y] = [x * c - y * s, x * s + y * c]
  return [x, y, z]
}

/** Base ortonormal (u, v) perpendicular a w. */
function base(w: number[]): [V3, V3] {
  const k = Math.abs(w[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]
  const u = unit(cruz(k, w))
  return [u, unit(cruz(w, u))]
}

// ------------------------------------------------------------------ acumulador de triângulos

/** Triângulos soltos (faces planas) e malhas suaves (vidro), por material. */
class Acumulador {
  planos = new Map<string, number[]>()
  suaves = new Map<string, { v: number[]; i: number[] }[]>()
  /** grupo da primitiva em construção */
  g = ''
  private chave(m: NomeMaterial) {
    return `${this.g}|${m}`
  }

  tri(m: NomeMaterial, a: number[], b: number[], c: number[]) {
    const k = this.chave(m)
    let l = this.planos.get(k)
    if (!l) this.planos.set(k, (l = []))
    l.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2])
  }
  quad(m: NomeMaterial, a: number[], b: number[], c: number[], d: number[]) {
    this.tri(m, a, b, c)
    this.tri(m, a, c, d)
  }
  suave(m: NomeMaterial, v: number[], i: number[]) {
    const k = this.chave(m)
    let l = this.suaves.get(k)
    if (!l) this.suaves.set(k, (l = []))
    l.push({ v, i })
  }
}

// ------------------------------------------------------------------ primitivas

function caixa(acc: Acumulador, p: Extract<Prim, { p: 'caixa' }>) {
  const [hx, hy, hz] = p.d.map((x) => x / 2)
  const cantos: V3[] = []
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) for (const sz of [-1, 1]) cantos.push(add(p.c, p.r ? girar([sx * hx, sy * hy, sz * hz], p.r) : [sx * hx, sy * hy, sz * hz]))
  // índice = (sx+1)/2*4 + (sy+1)/2*2 + (sz+1)/2
  const c = (x: number, y: number, z: number) => cantos[x * 4 + y * 2 + z]
  const faces = [
    [c(1, 0, 0), c(1, 1, 0), c(1, 1, 1), c(1, 0, 1)],
    [c(0, 0, 1), c(0, 1, 1), c(0, 1, 0), c(0, 0, 0)],
    [c(0, 1, 0), c(0, 1, 1), c(1, 1, 1), c(1, 1, 0)],
    [c(0, 0, 1), c(0, 0, 0), c(1, 0, 0), c(1, 0, 1)],
    [c(0, 0, 1), c(1, 0, 1), c(1, 1, 1), c(0, 1, 1)],
    [c(1, 0, 0), c(0, 0, 0), c(0, 1, 0), c(1, 1, 0)],
  ]
  for (const f of faces) acc.quad(p.m, f[0], f[1], f[2], f[3])
}

function cilindro(acc: Acumulador, p: Extract<Prim, { p: 'cil' }>) {
  const eixo = sub(p.b, p.a)
  const w = unit(eixo)
  const [u, v] = base(w)
  const n = p.seg ?? 20
  const r2 = p.r2 ?? p.r
  const ponto = (t: number, a: number, r: number) => add(add(t === 0 ? p.a : p.b, mul(u, Math.cos(a) * r)), mul(v, Math.sin(a) * r))
  for (let k = 0; k < n; k++) {
    const a0 = (k / n) * 2 * Math.PI, a1 = ((k + 1) / n) * 2 * Math.PI
    acc.quad(p.m, ponto(0, a0, p.r), ponto(0, a1, p.r), ponto(1, a1, r2), ponto(1, a0, r2))
    if (p.ri) {
      // tubo: parede de dentro e as duas coroas
      acc.quad(p.m, ponto(1, a0, p.ri), ponto(1, a1, p.ri), ponto(0, a1, p.ri), ponto(0, a0, p.ri))
      acc.quad(p.m, ponto(0, a0, p.r), ponto(0, a0, p.ri), ponto(0, a1, p.ri), ponto(0, a1, p.r))
      acc.quad(p.m, ponto(1, a1, r2), ponto(1, a1, p.ri), ponto(1, a0, p.ri), ponto(1, a0, r2))
    } else {
      acc.tri(p.m, p.a, ponto(0, a1, p.r), ponto(0, a0, p.r))
      acc.tri(p.m, p.b, ponto(1, a0, r2), ponto(1, a1, r2))
    }
  }
}

function esfera(acc: Acumulador, p: Extract<Prim, { p: 'esfera' }>) {
  const nl = 8, nm = 14
  const esc = p.esc ?? [1, 1, 1]
  const pt = (i: number, j: number): V3 => {
    const lat = (i / nl) * Math.PI - Math.PI / 2, lon = (j / nm) * 2 * Math.PI
    return [p.c[0] + p.r * esc[0] * Math.cos(lat) * Math.cos(lon), p.c[1] + p.r * esc[1] * Math.sin(lat), p.c[2] + p.r * esc[2] * Math.cos(lat) * Math.sin(lon)]
  }
  for (let i = 0; i < nl; i++) for (let j = 0; j < nm; j++) acc.quad(p.m, pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1))
}

function revolucao(acc: Acumulador, p: Extract<Prim, { p: 'rev' }>) {
  const w = unit(p.eixo)
  const [u, v] = base(w)
  const n = p.seg ?? 24
  const pt = (i: number, k: number) => {
    const [r, h] = p.perfil[i]
    const a = (k / n) * 2 * Math.PI
    return add(add(add(p.a, mul(w, h)), mul(u, Math.cos(a) * r)), mul(v, Math.sin(a) * r))
  }
  for (let i = 0; i + 1 < p.perfil.length; i++) for (let k = 0; k < n; k++) acc.quad(p.m, pt(i, k), pt(i, k + 1), pt(i + 1, k + 1), pt(i + 1, k))
}

function extrusao(acc: Acumulador, p: Extract<Prim, { p: 'ext' }>) {
  const eixos = { xy: [0, 1, 2], yz: [1, 2, 0], xz: [0, 2, 1] }[p.plano]
  const mk = (pt: number[], h: number): V3 => {
    const out: V3 = [0, 0, 0]
    out[eixos[0]] = p.c[eixos[0]] + pt[0]
    out[eixos[1]] = p.c[eixos[1]] + pt[1]
    out[eixos[2]] = p.c[eixos[2]] + h
    return out
  }
  const poly = p.poly
  const tris = ShapeUtils.triangulateShape(poly.map(([x, y]) => new Vector2(x, y)), [])
  for (const [a, b, c] of tris) {
    acc.tri(p.m, mk(poly[a], 0), mk(poly[b], 0), mk(poly[c], 0))
    acc.tri(p.m, mk(poly[a], p.h), mk(poly[c], p.h), mk(poly[b], p.h))
  }
  for (let i = 0; i < poly.length; i++) {
    const j = (i + 1) % poly.length
    acc.quad(p.m, mk(poly[i], 0), mk(poly[j], 0), mk(poly[j], p.h), mk(poly[i], p.h))
  }
}

// ------------------------------------------------------------------ perfis varridos (borrachas, frisos, para-choques)

/** Seções (u para fora no plano do caminho, v ao longo da normal do plano), em mm, polígono fechado. */
export function secao(nome: string, esc = 1): number[][] {
  const S = (pts: number[][]) => pts.map(([u, v]) => [u * esc, v * esc])
  switch (nome) {
    case 'bulbo': // tubo de borracha: dezesseis lados
      return S(Array.from({ length: 12 }, (_, k) => [Math.cos((k / 12) * 2 * Math.PI) * 6, Math.sin((k / 12) * 2 * Math.PI) * 6]))
    case 'U': // guarnição em U: abraça a borda da chapa (a boca fica para -u) e leva o lábio para o vidro
      return S([[-8, -6], [8, -6], [8, 6], [-8, 6], [-8, 4], [5, 4], [5, -4], [-8, -4]])
    case 'labio': // vedador de lábio: base achatada e um lábio inclinado
      return S([[0, 0], [10, 0], [10, 2], [3, 2], [-4, 9], [-6, 8], [-1, 2], [0, 2]])
    case 'friso': // friso cromado: perfil baixo de bordas arredondadas
      return S([[-4, 0], [-3, 2], [3, 2], [4, 0], [3, -1], [-3, -1]])
    case 'calha': // moldura da calha do teto
      return S([[-5, -2], [-5, 4], [-2, 7], [2, 7], [5, 4], [5, -2]])
    case 'tira': // tira protetora do para-choque: borracha larga e fina
      return S([[-2, -22], [2, -22], [2, 22], [-2, 22]])
    case 'pc': // para-choque: chapa em C (para fora é +u; a boca do C fica para trás)
      return S([[0, -60], [6, -60], [14, -52], [20, -30], [22, 0], [20, 30], [14, 52], [6, 60], [0, 60], [0, 56], [5, 56], [10, 48], [16, 28], [18, 0], [16, -28], [10, -48], [5, -56], [0, -56]])
    case 'coifa': // coifa do corta-fogo: aba de borracha
      return S([[-4, -3], [10, -1.5], [10, 1.5], [-4, 3], [-1, 0]])
    case 'chanfro': // cantoneira
      return S([[0, 0], [6, 0], [6, 2], [2, 2], [2, 6], [0, 6]])
    default:
      throw new Error('seção desconhecida: ' + nome)
  }
}

function pontosDoCaminho(c: Caminho, malhas: Malhas): { pts: V3[]; fechado: boolean } {
  if ('ref' in c) {
    const ctn = malhas.contornos[c.ref]
    if (!ctn) throw new Error('contorno desconhecido: ' + c.ref)
    return { pts: ctn.map((q) => [q[0], q[1], q[2]] as V3), fechado: c.fechado ?? !c.ref.startsWith('borda_teto') }
  }
  if ('pontos' in c) return { pts: c.pontos.map((q) => [q[0], q[1], q[2]] as V3), fechado: c.fechado ?? false }
  const { c: c0, semi, plano, n } = c.elipse
  const N = n ?? 28
  const pts = Array.from({ length: N }, (_, k): V3 => {
    const a = (k / N) * 2 * Math.PI
    const A = Math.cos(a) * semi[0], B = Math.sin(a) * semi[1]
    // plano 'x': a chapa é perpendicular a x (corta-fogo): semi = [y, z]
    return plano === 'x' ? [c0[0], c0[1] + A, c0[2] + B] : plano === 'y' ? [c0[0] + A, c0[1], c0[2] + B] : [c0[0] + A, c0[1] + B, c0[2]]
  })
  return { pts, fechado: true }
}

const CENTRO_DO_CARRO: V3 = [-236, 700, 0]

function varrer(acc: Acumulador, p: Extract<Prim, { p: 'varrer' }>, malhas: Malhas) {
  const { pts: todos, fechado: fechadoOrig } = pontosDoCaminho(p.caminho, malhas)
  let pts = todos
  let fechado = fechadoOrig
  if (p.trecho) {
    pts = todos.slice(p.trecho[0], p.trecho[1] + 1)
    fechado = false
  }
  const N = pts.length
  if (N < 2) return
  // normal do plano do caminho (Newell para laços; a dada ou a vertical para trechos abertos)
  let np: V3
  if (p.normal) np = unit(p.normal)
  else if (fechado) {
    np = [0, 0, 0]
    for (let i = 0; i < N; i++) {
      const a = pts[i], b = pts[(i + 1) % N]
      np = [np[0] + (a[1] - b[1]) * (a[2] + b[2]), np[1] + (a[2] - b[2]) * (a[0] + b[0]), np[2] + (a[0] - b[0]) * (a[1] + b[1])]
    }
    np = unit(np)
    // a normal aponta para longe do carro
    const centro = pts.reduce((s, q) => add(s, q), [0, 0, 0] as V3).map((x) => x / N)
    if (dot(np, sub(centro, CENTRO_DO_CARRO)) < 0) np = mul(np, -1)
  } else np = [0, 1, 0]
  const centro = pts.reduce((s, q) => add(s, q), [0, 0, 0] as V3).map((x) => x / N)
  const sec = secao(p.secao, p.esc ?? 1).map(([u, v]) => [u + (p.u0 ?? 0), v + (p.v0 ?? 0)])
  const M = sec.length
  const aneis: V3[][] = []
  for (let i = 0; i < N; i++) {
    const a = pts[fechado ? (i + N - 1) % N : Math.max(0, i - 1)]
    const b = pts[fechado ? (i + 1) % N : Math.min(N - 1, i + 1)]
    const T = unit(sub(b, a))
    let S = unit(cruz(np, T))
    if (fechado) {
      // para fora do laço
      if (dot(S, sub(pts[i], centro)) < 0) S = mul(S, -1)
    } else if ((p.lado ?? 1) < 0) S = mul(S, -1)
    aneis.push(sec.map(([u, v]) => add(add(pts[i], mul(S, u)), mul(np, v))))
  }
  const voltas = fechado ? N : N - 1
  for (let i = 0; i < voltas; i++) {
    const A = aneis[i], B = aneis[(i + 1) % N]
    for (let k = 0; k < M; k++) acc.quad(p.m, A[k], A[(k + 1) % M], B[(k + 1) % M], B[k])
  }
  if (!fechado) {
    for (const [anel, inv] of [[aneis[0], true], [aneis[N - 1], false]] as [V3[], boolean][]) {
      const tris = ShapeUtils.triangulateShape(sec.map(([u, v]) => new Vector2(u, v)), [])
      for (const [a, b, c] of tris) inv ? acc.tri(p.m, anel[a], anel[c], anel[b]) : acc.tri(p.m, anel[a], anel[b], anel[c])
    }
  }
}

// ------------------------------------------------------------------ vidro

/** Casca do vidro: a superfície da lataria engrossada para dentro do carro, com as bordas fechadas. */
function vidro(acc: Acumulador, p: Extract<Prim, { p: 'vidro' }>, malhas: Malhas) {
  const m = malhas.vidros[p.fonte]
  if (!m) throw new Error('vidro desconhecido: ' + p.fonte)
  const nv = m.v.length
  const normais = m.v.map(() => [0, 0, 0] as V3)
  for (const [a, b, c] of m.t) {
    const n = cruz(sub(m.v[b], m.v[a]), sub(m.v[c], m.v[a]))
    for (const i of [a, b, c]) normais[i] = add(normais[i], n)
  }
  const centro = m.v.reduce((s, q) => add(s, q), [0, 0, 0] as V3).map((x) => x / nv)
  // as normais apontam para fora do carro; a espessura cresce para dentro
  const fora = dot(normais.reduce((s, q) => add(s, q), [0, 0, 0] as V3), sub(centro, CENTRO_DO_CARRO)) >= 0 ? 1 : -1
  const nn = normais.map((n) => mul(unit(n), fora))
  const v: number[] = []
  for (const q of m.v) v.push(...q)
  for (let i = 0; i < nv; i++) v.push(...sub(m.v[i], mul(nn[i], p.esp)))
  const idx: number[] = []
  for (const [a, b, c] of m.t) {
    // a orientação do triângulo original vira para fora
    const n = cruz(sub(m.v[b], m.v[a]), sub(m.v[c], m.v[a]))
    const ok = dot(n, nn[a]) >= 0
    idx.push(...(ok ? [a, b, c] : [a, c, b]))
    idx.push(...(ok ? [a + nv, c + nv, b + nv] : [a + nv, b + nv, c + nv]))
  }
  // bordas: arestas que só um triângulo usa
  const cont = new Map<string, [number, number, number]>()
  for (const [a, b, c] of m.t)
    for (const [i, j] of [[a, b], [b, c], [c, a]]) {
      const k = i < j ? `${i}_${j}` : `${j}_${i}`
      const e = cont.get(k)
      if (e) e[2]++
      else cont.set(k, [i, j, 1])
    }
  for (const [i, j, n] of cont.values()) if (n === 1) idx.push(i, j, j + nv, i, j + nv, i + nv)
  acc.suave(p.m, v, idx)
}


// ------------------------------------------------------------------ cinta e superfície sobre grade (interior, lote 19)

/** Fita ao longo de uma poligonal: quatro faixas de quadrados entre quadros consecutivos e as duas tampas. */
function faixa(acc: Acumulador, p: Extract<Prim, { p: 'faixa' }>) {
  const pts = p.pontos
  const n = pts.length
  if (n < 2) return
  const lat = unit(p.lat ?? [0, 0, 1])
  const dirs: V3[] = []
  for (let i = 0; i + 1 < n; i++) dirs.push(unit(sub(pts[i + 1], pts[i])))
  const quadros = pts.map((c, i) => {
    const t = i === 0 ? dirs[0] : i === n - 1 ? dirs[n - 2] : unit(add(dirs[i - 1], dirs[i]))
    const w = unit(sub(lat, mul(t, dot(lat, t))))
    return { c, w, h: unit(cruz(t, w)) }
  })
  const cantos = (q: { c: number[]; w: V3; h: V3 }): V3[] => {
    const a = p.larg / 2, b = p.esp / 2
    return [
      add(add(q.c, mul(q.w, a)), mul(q.h, b)), add(add(q.c, mul(q.w, -a)), mul(q.h, b)),
      add(add(q.c, mul(q.w, -a)), mul(q.h, -b)), add(add(q.c, mul(q.w, a)), mul(q.h, -b)),
    ]
  }
  const cs = quadros.map(cantos)
  for (let i = 0; i + 1 < n; i++) for (let k = 0; k < 4; k++) acc.quad(p.m, cs[i][k], cs[i][(k + 1) % 4], cs[i + 1][(k + 1) % 4], cs[i + 1][k])
  for (const i of [0, n - 1]) acc.quad(p.m, cs[i][0], cs[i][1], cs[i][2], cs[i][3])
}

/** Tampo e fundo (esp mm abaixo) sobre uma grade de alturas, mais a borda de fora. */
function grade(acc: Acumulador, p: Extract<Prim, { p: 'grade' }>) {
  const nx = p.x.length, nz = p.z.length
  const topo = (i: number, k: number): V3 => [p.x[i], p.y[i][k], p.z[k]]
  const fundo = (i: number, k: number): V3 => [p.x[i], p.y[i][k] - p.esp, p.z[k]]
  for (let i = 0; i + 1 < nx; i++)
    for (let k = 0; k + 1 < nz; k++) {
      acc.quad(p.m, topo(i, k), topo(i, k + 1), topo(i + 1, k + 1), topo(i + 1, k))
      acc.quad(p.m, fundo(i, k), fundo(i + 1, k), fundo(i + 1, k + 1), fundo(i, k + 1))
    }
  for (let i = 0; i + 1 < nx; i++) {
    acc.quad(p.m, topo(i, 0), topo(i + 1, 0), fundo(i + 1, 0), fundo(i, 0))
    acc.quad(p.m, topo(i, nz - 1), fundo(i, nz - 1), fundo(i + 1, nz - 1), topo(i + 1, nz - 1))
  }
  for (let k = 0; k + 1 < nz; k++) {
    acc.quad(p.m, topo(0, k), fundo(0, k), fundo(0, k + 1), topo(0, k + 1))
    acc.quad(p.m, topo(nx - 1, k), topo(nx - 1, k + 1), fundo(nx - 1, k + 1), fundo(nx - 1, k))
  }
}

// ------------------------------------------------------------------ texto em relevo (fonte de pontos 5x7, só as letras usadas)

const LETRAS: Record<string, string[]> = {
  D: ['1110', '1001', '1001', '1001', '1001', '1001', '1110'],
  I: ['111', '010', '010', '010', '010', '010', '111'],
  P: ['1110', '1001', '1001', '1110', '1000', '1000', '1000'],
  L: ['1000', '1000', '1000', '1000', '1000', '1000', '1111'],
  O: ['0110', '1001', '1001', '1001', '1001', '1001', '0110'],
  M: ['10001', '11011', '10101', '10001', '10001', '10001', '10001'],
  A: ['0110', '1001', '1001', '1111', '1001', '1001', '1001'],
  T: ['11111', '00100', '00100', '00100', '00100', '00100', '00100'],
  S: ['0111', '1000', '1000', '0110', '0001', '0001', '1110'],
  E: ['1111', '1000', '1000', '1110', '1000', '1000', '1111'],
  '0': ['0110', '1001', '1011', '1101', '1001', '1001', '0110'],
  '1': ['010', '110', '010', '010', '010', '010', '111'],
  '2': ['0110', '1001', '0001', '0010', '0100', '1000', '1111'],
  '3': ['1110', '0001', '0001', '0110', '0001', '0001', '1110'],
  '4': ['0010', '0110', '1010', '1010', '1111', '0010', '0010'],
  '5': ['1111', '1000', '1110', '0001', '0001', '1001', '0110'],
  '6': ['0110', '1000', '1110', '1001', '1001', '1001', '0110'],
  '7': ['1111', '0001', '0010', '0100', '0100', '0100', '0100'],
  '8': ['0110', '1001', '1001', '0110', '1001', '1001', '0110'],
  '9': ['0110', '1001', '1001', '0111', '0001', '0001', '0110'],
  C: ['0111', '1000', '1000', '1000', '1000', '1000', '0111'],
  F: ['1111', '1000', '1000', '1110', '1000', '1000', '1000'],
  H: ['1001', '1001', '1001', '1111', '1001', '1001', '1001'],
  R: ['1110', '1001', '1001', '1110', '1010', '1001', '1001'],
  X: ['1001', '1001', '0110', '0110', '0110', '1001', '1001'],
  K: ['1001', '1010', '1100', '1100', '1010', '1001', '1001'],
  B: ['1110', '1001', '1001', '1110', '1001', '1001', '1110'],
  N: ['1001', '1101', '1101', '1011', '1011', '1001', '1001'],
  U: ['1001', '1001', '1001', '1001', '1001', '1001', '0110'],
  G: ['0111', '1000', '1000', '1011', '1001', '1001', '0111'],
  V: ['1001', '1001', '1001', '1001', '1001', '0110', '0110'],
  Z: ['1111', '0001', '0010', '0100', '1000', '1000', '1111'],
  '/': ['0001', '0001', '0010', '0010', '0100', '0100', '1000'],
  '-': ['0000', '0000', '0000', '1111', '0000', '0000', '0000'],
  '.': ['0', '0', '0', '0', '0', '0', '1'],
}

type Texto = Extract<Prim, { p: 'texto' }>

/** O sentido em que o texto corre (da primeira para a última letra), no referencial do carro. */
export function vetorLeitura(p: Pick<Texto, 'plano' | 'sentido'>): V3 {
  const s = p.sentido ?? 1
  return p.plano === 'yz' ? [0, 0, s] : [s, 0, 0]
}

/**
 * Para onde o texto tem de correr para ler certo visto de fora. A face com o relevo olha para o lado do sinal de `relevo` (-x ou +x no plano yz; -z ou +z no xy);
 * quem olha de fora olha no sentido contrário e a direita dele é (olhar x cima): plano yz, -n em z; plano xy, +n em x.
 */
export function leituraCerta(p: Pick<Texto, 'plano' | 'relevo'>): V3 {
  const n = Math.sign(p.relevo)
  return p.plano === 'yz' ? [0, 0, -n] : [n, 0, 0]
}

/** Letras de bloco (pontos de 1/7 da altura), lendo da esquerda para a direita de quem olha de fora. Plano yz: a chapa olha para ±x (traseira) e o texto corre em z;
 * plano xy: a chapa olha para ±z (lateral) e o texto corre em x; `relevo` é a espessura, com o sinal do lado de fora (a face da chapa é c). */
function texto(acc: Acumulador, p: Extract<Prim, { p: 'texto' }>) {
  const ponto = p.alt / 7
  const sentido = p.sentido ?? 1 // +1: o texto corre para +z (plano yz) ou +x (plano xy)
  const lateral = p.plano === 'xy'
  let z = 0
  for (const ch of p.texto.toUpperCase()) {
    const g = LETRAS[ch]
    if (!g) {
      z += ponto * 3
      continue
    }
    for (let l = 0; l < 7; l++)
      for (let k = 0; k < g[l].length; k++)
        if (g[l][k] === '1')
          caixa(acc, {
            p: 'caixa',
            c: lateral
              ? [p.c[0] + sentido * (z + (k + 0.5) * ponto), p.c[1] + p.alt - (l + 0.5) * ponto, p.c[2] + p.relevo / 2]
              : [p.c[0] + p.relevo / 2, p.c[1] + p.alt - (l + 0.5) * ponto, p.c[2] + sentido * (z + (k + 0.5) * ponto)],
            d: lateral ? [ponto, ponto, Math.abs(p.relevo)] : [Math.abs(p.relevo), ponto, ponto],
            m: p.m,
          })
    z += (g[0].length + 1) * ponto
  }
}

// ------------------------------------------------------------------ montagem

function planaGeo(tris: number[], espelho: boolean): BufferGeometry {
  const pos = new Float32Array(tris.length)
  for (let i = 0; i < tris.length; i += 9) {
    // espelho em z: a ordem do triângulo se inverte, para a face continuar para fora
    const o = espelho ? [0, 1, 2, 6, 7, 8, 3, 4, 5] : [0, 1, 2, 3, 4, 5, 6, 7, 8]
    for (let k = 0; k < 9; k++) pos[i + k] = tris[i + o[k]] * MM
    if (espelho) {
      pos[i + 2] *= -1
      pos[i + 5] *= -1
      pos[i + 8] *= -1
    }
  }
  const g = new BufferGeometry()
  g.setAttribute('position', new Float32BufferAttribute(pos, 3))
  g.computeVertexNormals()
  return g
}

function suaveGeo(partes: { v: number[]; i: number[] }[], espelho: boolean): BufferGeometry {
  const v: number[] = []
  const idx: number[] = []
  for (const s of partes) {
    const b = v.length / 3
    for (let k = 0; k < s.v.length; k += 3) v.push(s.v[k] * MM, s.v[k + 1] * MM, (espelho ? -s.v[k + 2] : s.v[k + 2]) * MM)
    for (let k = 0; k < s.i.length; k += 3) idx.push(b + s.i[k], b + (espelho ? s.i[k + 2] : s.i[k + 1]), b + (espelho ? s.i[k + 1] : s.i[k + 2]))
  }
  const g = new BufferGeometry()
  g.setAttribute('position', new Float32BufferAttribute(v, 3))
  g.setIndex(idx)
  g.computeVertexNormals()
  return g
}

/** Constrói as geometrias (uma por material) de uma forma; `espelho` gera o lado D (z -> -z). */
export function construir(forma: Forma, malhas: Malhas, espelho = false): ParteGeo[] {
  const acc = new Acumulador()
  for (const p of forma.prims) {
    acc.g = p.g ?? ''
    switch (p.p) {
      case 'caixa': caixa(acc, p); break
      case 'cil': cilindro(acc, p); break
      case 'esfera': esfera(acc, p); break
      case 'rev': revolucao(acc, p); break
      case 'ext': extrusao(acc, p); break
      case 'varrer': varrer(acc, p, malhas); break
      case 'vidro': vidro(acc, p, malhas); break
      case 'texto': texto(acc, p); break
      case 'faixa': faixa(acc, p); break
      case 'grade': grade(acc, p); break
    }
  }
  const saida: ParteGeo[] = []
  const separa = (k: string) => [k.slice(0, k.indexOf('|')), k.slice(k.indexOf('|') + 1) as NomeMaterial] as const
  for (const [k, tris] of acc.planos) if (tris.length) saida.push({ grupo: separa(k)[0], material: separa(k)[1], geometria: planaGeo(tris, espelho) })
  for (const [k, partes] of acc.suaves) saida.push({ grupo: separa(k)[0], material: separa(k)[1], geometria: suaveGeo(partes, espelho) })
  return saida
}

/** Caixa (mm) que envolve todas as geometrias (que estão em metros). */
export function limites(partes: ParteGeo[]): { min: V3; max: V3 } {
  const min: V3 = [Infinity, Infinity, Infinity]
  const max: V3 = [-Infinity, -Infinity, -Infinity]
  for (const { geometria } of partes) {
    const a = geometria.getAttribute('position')
    for (let i = 0; i < a.count; i++)
      for (let k = 0; k < 3; k++) {
        const x = a.getComponent(i, k) / MM
        if (x < min[k]) min[k] = x
        if (x > max[k]) max[k] = x
      }
  }
  return { min, max }
}
