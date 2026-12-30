/**
 * Folga das linhas medida por malha (mm): a malha de cada peça (node do glb ou forma procedural) numa árvore de caixas, e a
 * curva de cada linha amostrada a cada PASSO_MM com o raio externo. Usado pelo planejador (tools/planejar_linhas.mjs) e
 * pelos testes (tests/linhas_cruzamento.test.ts). Só roda no node.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO, type Node } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Matrix4, Quaternion, Vector3 } from 'three'
import { CURSO_DIANT, CURSO_TRAS, SEM_CURSO, VOLANTE_MAX, posesChassi } from '../src/chassi'
import { construir, type Forma, type Malhas } from '../src/acabamento_geom'
import { pecas } from '../src/data'
import { analisar, componentes, curvaDe, linhas, type Linha } from '../src/linhas'

export const PASSO_MM = 5
export const CARROCERIA = new Set(pecas.filter((p) => p.sistema === 'carroceria').map((p) => p.id))
export const MARGEM_MM = 3

const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(c: string): T => JSON.parse(readFileSync(raiz + c, 'utf-8').replace(/^\uFEFF/, '')) as T

// ---------------------------------------------------------------- árvore de triângulos

/** t: 9 números por triângulo (mm). */
export class Malha {
  private nos: number[] = [] // por nó: minx miny minz maxx maxy maxz, filho esquerdo (ou -1), ini, n
  private ordem: number[]
  readonly caixa: [number, number, number, number, number, number]
  constructor(
    readonly id: string,
    readonly t: Float64Array,
  ) {
    this.ordem = Array.from({ length: t.length / 9 }, (_, i) => i)
    this.montar(0, this.ordem.length)
    this.caixa = this.nos.slice(0, 6) as Malha['caixa']
  }

  private montar(ini: number, fim: number): number {
    const eu = this.nos.length / 9
    const c = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
    for (let k = ini; k < fim; k++) {
      const b = this.ordem[k] * 9
      for (let v = 0; v < 9; v++) {
        const e = v % 3
        c[e] = Math.min(c[e], this.t[b + v])
        c[e + 3] = Math.max(c[e + 3], this.t[b + v])
      }
    }
    this.nos.push(...c, -1, ini, fim - ini)
    if (fim - ini <= 8) return eu
    const dim = [c[3] - c[0], c[4] - c[1], c[5] - c[2]]
    const e = dim.indexOf(Math.max(...dim))
    const meio = (k: number) => this.t[k * 9 + e] + this.t[k * 9 + 3 + e] + this.t[k * 9 + 6 + e]
    const trecho = this.ordem.slice(ini, fim).sort((a, b) => meio(a) - meio(b))
    for (let k = 0; k < trecho.length; k++) this.ordem[ini + k] = trecho[k]
    const m = (ini + fim) >> 1
    this.montar(ini, m)
    this.nos[eu * 9 + 6] = this.montar(m, fim)
    return eu
  }

  /** Distância (mm) do ponto à superfície, se menor que `ate`; senão `ate`. */
  distancia(x: number, y: number, z: number, ate: number): number {
    let melhor = ate * ate
    const n = this.nos
    const caixa = (i: number) => {
      const b = i * 9
      const dx = Math.max(n[b] - x, 0, x - n[b + 3])
      const dy = Math.max(n[b + 1] - y, 0, y - n[b + 4])
      const dz = Math.max(n[b + 2] - z, 0, z - n[b + 5])
      return dx * dx + dy * dy + dz * dz
    }
    const pilha = [0]
    while (pilha.length) {
      const i = pilha.pop()!
      if (caixa(i) >= melhor) continue
      const esq = n[i * 9 + 6]
      if (esq >= 0) {
        pilha.push(i + 1, esq)
        continue
      }
      for (let k = n[i * 9 + 7], f = k + n[i * 9 + 8]; k < f; k++) melhor = Math.min(melhor, pontoTriangulo(x, y, z, this.t, this.ordem[k] * 9))
    }
    return Math.sqrt(melhor)
  }
}

/** Quadrado da distância de um ponto a um triângulo (Ericson). */
function pontoTriangulo(px: number, py: number, pz: number, t: Float64Array, o: number): number {
  const ax = t[o], ay = t[o + 1], az = t[o + 2]
  const abx = t[o + 3] - ax, aby = t[o + 4] - ay, abz = t[o + 5] - az
  const acx = t[o + 6] - ax, acy = t[o + 7] - ay, acz = t[o + 8] - az
  const apx = px - ax, apy = py - ay, apz = pz - az
  const d = (v: number, w: number) => {
    const x = apx - abx * v - acx * w, y = apy - aby * v - acy * w, z = apz - abz * v - acz * w
    return x * x + y * y + z * z
  }
  const d1 = abx * apx + aby * apy + abz * apz
  const d2 = acx * apx + acy * apy + acz * apz
  if (d1 <= 0 && d2 <= 0) return d(0, 0)
  const d3 = d1 - (abx * abx + aby * aby + abz * abz)
  const d4 = d2 - (abx * acx + aby * acy + abz * acz)
  if (d3 >= 0 && d4 <= d3) return d(1, 0)
  const vc = d1 * d4 - d3 * d2
  if (vc <= 0 && d1 >= 0 && d3 <= 0) return d(d1 / (d1 - d3), 0)
  const d5 = d1 - (abx * acx + aby * acy + abz * acz)
  const d6 = d2 - (acx * acx + acy * acy + acz * acz)
  if (d6 >= 0 && d5 <= d6) return d(0, 1)
  const vb = d5 * d2 - d1 * d6
  if (vb <= 0 && d2 >= 0 && d6 <= 0) return d(0, d2 / (d2 - d6))
  const va = d3 * d6 - d5 * d4
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
    const w = (d4 - d3) / (d4 - d3 + (d5 - d6))
    return d(1 - w, w)
  }
  const den = 1 / (va + vb + vc || 1)
  return d(vb * den, vc * den)
}

// ---------------------------------------------------------------- malhas do carro

/** A malha (mm, referencial do carro) de cada peça do carro (menos o monobloco, que os painéis substituem) e de cada componente. */
export async function malhasDoCarro(): Promise<Malha[]> {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
  const acab = ler<Malhas>('data/acabamento_malhas.json')
  const formas: Record<string, Forma> = {}
  for (const a of ['acabamento', 'interior', 'mecanica20', 'eletrica21']) Object.assign(formas, ler<{ formas: Record<string, Forma> }>(`data/${a}.json`).formas)
  const docs = new Map<string, Map<string, Node>>()
  const nodes = async (arquivo: string) => {
    if (!docs.has(arquivo)) {
      const doc = await io.readBinary(new Uint8Array(readFileSync(`${raiz}public/models/${arquivo}`)))
      docs.set(arquivo, new Map(doc.getRoot().listNodes().map((n) => [n.getName(), n])))
    }
    return docs.get(arquivo)!
  }
  const local = (n: Node) => new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))
  const saida: Malha[] = []
  const v = new Vector3()
  const juntar = (id: string, t: number[]) => t.length && saida.push(new Malha(id, Float64Array.from(t)))
  for (const p of pecas) {
    if (p.id === 'monobloco') continue
    const t: number[] = []
    if (p.forma) {
      const gemea = p.id.endsWith('_d') && p.forma !== p.id
      for (const { geometria } of construir(formas[p.forma], acab, gemea)) {
        const g = geometria.index ? geometria.toNonIndexed() : geometria
        const a = g.getAttribute('position')
        for (let i = 0; i < a.count; i++) t.push(a.getX(i) * 1000, a.getY(i) * 1000, a.getZ(i) * 1000)
      }
    } else if (p.glb) {
      const [arquivo, nome] = p.glb.split('#')
      const no = (await nodes(arquivo)).get(nome)
      if (!no) throw new Error(`${p.id}: node ${p.glb} não existe`)
      const visita = (n: Node, m: Matrix4) => {
        for (const prim of n.getMesh()?.listPrimitives() ?? []) {
          const a = prim.getAttribute('POSITION')!
          const idx = prim.getIndices()
          const total = idx ? idx.getCount() : a.getCount()
          for (let i = 0; i < total; i++) {
            v.fromArray(a.getElement(idx ? idx.getScalar(i) : i, [0, 0, 0])).applyMatrix4(m).multiplyScalar(1000)
            t.push(v.x, v.y, v.z)
          }
        }
        for (const f of n.listChildren()) visita(f, m.clone().multiply(local(f)))
      }
      visita(no, new Matrix4().fromArray(no.getWorldMatrix()))
    }
    juntar(p.id, t)
  }
  for (const [id, c] of Object.entries(componentes)) {
    const [px, py, pz] = c.geo.pos
    const [a, b, d] = c.geo.tipo === 'box' ? c.geo.dim! : [2 * c.geo.r!, c.geo.h ?? 2 * c.geo.r!, 2 * c.geo.r!]
    const q = (i: number) => [px + (i & 1 ? a : -a) / 2, py + (i & 2 ? b : -b) / 2, pz + (i & 4 ? d : -d) / 2]
    const faces = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    juntar(id, faces.flatMap(([i, j, k, l]) => [i, j, k, i, k, l].flatMap(q)))
  }
  return saida
}

// ---------------------------------------------------------------- obstáculos e poses

/** Uma peça como obstáculo: a malha em repouso e, para as que se mexem, as inversas das poses extremas (com a menor escala). */
export type Obstaculo = { id: string; malha: Malha; poses: { inversa: Matrix4; escala: number }[]; caixa: number[]; semRepouso?: boolean }

export function casosExtremos(): { nome: string; poses: Map<string, Matrix4> }[] {
  const casos: { nome: string; poses: Map<string, Matrix4> }[] = []
  for (const v of [-VOLANTE_MAX, 0, VOLANTE_MAX])
    for (const de of CURSO_DIANT) for (const dd of CURSO_DIANT) casos.push({ nome: `volante ${v}, curso ${de}/${dd}`, poses: posesChassi(v, { ...SEM_CURSO, de, dd }) })
  for (const te of CURSO_TRAS) for (const td of CURSO_TRAS) casos.push({ nome: `traseira ${te}/${td}`, poses: posesChassi(0, { ...SEM_CURSO, te, td }) })
  return casos
}

/** As peças que não são obstáculo: os troncos antigos do chicote e as peças que uma linha substitui (somem quando as linhas aparecem). */
export const foraDaConta = new Set([...pecas.filter((p) => p.sistema === 'chicote').map((p) => p.id), ...linhas.flatMap((l) => (l.substitui ? [l.substitui] : []))])

const v3 = new Vector3()
function caixaMovida(c: number[], m: Matrix4, soma: number[]) {
  for (let i = 0; i < 8; i++) {
    v3.set(c[i & 1 ? 3 : 0], c[i & 2 ? 4 : 1], c[i & 4 ? 5 : 2]).applyMatrix4(m)
    const q = [v3.x, v3.y, v3.z]
    for (let e = 0; e < 3; e++) {
      soma[e] = Math.min(soma[e], q[e])
      soma[e + 3] = Math.max(soma[e + 3], q[e])
    }
  }
}

/** Os obstáculos; `casos` junta a cada peça móvel todas as posições dela nas poses extremas (o volume varrido). */
export function obstaculos(malhas: Malha[], casos: { poses: Map<string, Matrix4> }[] = casosExtremos()): Obstaculo[] {
  return malhas
    .filter((m) => !foraDaConta.has(m.id))
    .map((malha) => {
      const vistas = new Map<string, Matrix4>()
      for (const c of casos) {
        const m = c.poses.get(malha.id)
        if (m) vistas.set(m.elements.map((x) => Math.round(x * 100)).join(), m)
      }
      const caixa = [...malha.caixa]
      const poses = [...vistas.values()].map((m) => {
        caixaMovida(malha.caixa, m, caixa)
        const e = new Vector3().setFromMatrixScale(m)
        return { inversa: m.clone().invert(), escala: Math.min(e.x, e.y, e.z, 1) }
      })
      return { id: malha.id, malha, poses, caixa }
    })
}

/** Só a posição da pose (as peças móveis saem do repouso): para as linhas que se mexem junto. */
export const naPose = (lista: Obstaculo[]) => lista.map((o) => (o.poses.length ? { ...o, semRepouso: true } : o))

/** Distância (mm) à peça, em repouso ou em qualquer das poses, se menor que `ate`. */
export function distanciaA(o: Obstaculo, x: number, y: number, z: number, ate: number): number {
  let d = o.semRepouso ? ate : o.malha.distancia(x, y, z, ate)
  for (const p of o.poses) {
    v3.set(x, y, z).applyMatrix4(p.inversa)
    d = Math.min(d, o.malha.distancia(v3.x, v3.y, v3.z, ate / p.escala) * p.escala)
  }
  return d
}

// ---------------------------------------------------------------- amostras das linhas

export type Amostras = { linha: Linha; raio: number; comprimento: number; p: Vector3[]; s: number[] }

export function amostrar(l: Linha, poses?: Map<string, Matrix4>): Amostras {
  // como o app desenha (src/CamadaLinhas.tsx): só a pose da peça que a linha segue
  const curva = curvaDe(l, l.segue ? poses?.get(l.segue) : undefined)
  const comprimento = curva.getLength()
  curva.arcLengthDivisions = Math.max(200, Math.ceil(comprimento))
  curva.updateArcLengths()
  const n = Math.max(1, Math.ceil(comprimento / (PASSO_MM - 0.5))) // folga para o erro da tabela de comprimento de arco
  return { linha: l, raio: l.diametro_mm / 2, comprimento, p: curva.getSpacedPoints(n), s: Array.from({ length: n + 1 }, (_, k) => (comprimento * k) / n) }
}

export { analisar, linhas }

// ---------------------------------------------------------------- o que não conta

/** Trecho de cada ponta que não conta contra a peça em que a linha começa ou termina: a guia reta do bocal (ou 40 mm sem bocal). */
export const guiaDaPonta = (l: Linha) => l.guia_mm ?? 40
/** Meia janela, ao longo da linha, em que ela encosta na peça em que a presilha está presa. */
export const JANELA_PRESILHA_MM = 30

/** Passagem declarada em linhas.json: a linha atravessa a peça por um furo (ou termina dentro do conjunto) naquele ponto. */
export type Passagem = { peca: string; ponto: [number, number, number]; raio_mm: number; motivo: string }
export const passagensDe = (l: Linha) => ((l as Linha & { passagens?: Passagem[] }).passagens ?? []) as Passagem[]

/** O chicote passa pelos próprios conectores e passa-fios. */
export const ehDoChicote = (l: Linha, peca: string) => l.sistema === 'chicote' && /^(conector_|passa_fio_)/.test(peca)

/** Isenções que não dependem do comprimento ao longo da linha (ponto e peça). */
export function isentaNoPonto(l: Linha, p: Vector3, peca: string): boolean {
  if (peca === l.substitui || ehDoChicote(l, peca)) return true
  return passagensDe(l).some((q) => q.peca === peca && Math.hypot(p.x - q.ponto[0], p.y - q.ponto[1], p.z - q.ponto[2]) <= q.raio_mm)
}

export function isentaEm(a: Amostras, k: number, peca: string): boolean {
  const l = a.linha
  const s = a.s[k]
  if (isentaNoPonto(l, a.p[k], peca)) return true
  const g = guiaDaPonta(l)
  if (s <= g && peca === l.origem.peca) return true
  if (a.comprimento - s <= g && peca === l.destino.peca) return true
  // a presilha do 'monobloco' prende a linha numa das chapas da carroceria
  return l.presilhas.some((c) => (c.peca === peca || (c.peca === 'monobloco' && CARROCERIA.has(peca))) && Math.abs(c.s * a.comprimento - s) <= JANELA_PRESILHA_MM)
}

export type Toque = { linha: string; outra: string; folgaMm: number; ponto: [number, number, number]; s: number; amostras: number }

/** Para cada peça que a linha toca (folga < MARGEM_MM), o pior ponto. */
export function toquesEmPecas(a: Amostras, lista: Obstaculo[], isenta = isentaEm): Toque[] {
  const piores = new Map<string, Toque>()
  const ate = a.raio + MARGEM_MM
  const caixa = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
  for (const p of a.p) {
    const c = [p.x, p.y, p.z]
    for (let e = 0; e < 3; e++) {
      caixa[e] = Math.min(caixa[e], c[e])
      caixa[e + 3] = Math.max(caixa[e + 3], c[e])
    }
  }
  for (const m of lista) {
    if ([0, 1, 2].some((e) => m.caixa[e] > caixa[e + 3] + ate || m.caixa[e + 3] < caixa[e] - ate)) continue
    for (let k = 0; k < a.p.length; k++) {
      const p = a.p[k]
      const d = distanciaA(m, p.x, p.y, p.z, ate)
      if (d >= ate - 1e-6 || isenta(a, k, m.id)) continue
      const folga = d - a.raio
      const t = piores.get(m.id)
      if (!t) piores.set(m.id, { linha: a.linha.id, outra: m.id, folgaMm: folga, ponto: [p.x, p.y, p.z].map(Math.round) as Toque['ponto'], s: Math.round(a.s[k]), amostras: 1 })
      else {
        t.amostras++
        if (folga < t.folgaMm) Object.assign(t, { folgaMm: folga, ponto: [p.x, p.y, p.z].map(Math.round), s: Math.round(a.s[k]) })
      }
    }
  }
  return [...piores.values()]
}

export type Feixe = { id: string; nome: string; linhas: string[]; raio_mm: number; trecho: [number, number, number][] }
export const feixes = (ler<{ feixes?: Feixe[] }>('data/linhas.json').feixes ?? []) as Feixe[]

export function distanciaAoTrecho(trecho: number[][], p: Vector3): number {
  let d = Infinity
  const a = new Vector3(), ab = new Vector3(), q = new Vector3()
  for (let i = 1; i < trecho.length; i++) {
    a.fromArray(trecho[i - 1])
    ab.fromArray(trecho[i]).sub(a)
    const t = Math.min(1, Math.max(0, q.copy(p).sub(a).dot(ab) / (ab.lengthSq() || 1)))
    d = Math.min(d, q.copy(a).addScaledVector(ab, t).distanceTo(p))
  }
  return d
}

/** Os dois pontos estão num feixe (ou presilha) em que as duas linhas são declaradas presas juntas. */
export function juntas(a: string, pa: Vector3, b: string, pb: Vector3, lista = feixes): boolean {
  return lista.some((f) => f.linhas.includes(a) && f.linhas.includes(b) && distanciaAoTrecho(f.trecho, pa) <= f.raio_mm && distanciaAoTrecho(f.trecho, pb) <= f.raio_mm)
}

/** Pares de linhas com folga < raio1 + raio2 + MARGEM_MM fora de feixe declarado, com o pior ponto de cada par. */
export function toquesEntreLinhas(todas: Amostras[], lista = feixes): Toque[] {
  const CEL = 20
  const grade = new Map<string, [number, number][]>()
  todas.forEach((a, i) =>
    a.p.forEach((p, k) => {
      const c = `${Math.floor(p.x / CEL)},${Math.floor(p.y / CEL)},${Math.floor(p.z / CEL)}`
      const v = grade.get(c)
      if (v) v.push([i, k])
      else grade.set(c, [[i, k]])
    }),
  )
  const maior = Math.max(...todas.map((a) => a.raio))
  const piores = new Map<string, Toque>()
  todas.forEach((a, i) => {
    const n = Math.ceil((a.raio + maior + MARGEM_MM) / CEL)
    a.p.forEach((p, k) => {
      const [x, y, z] = [Math.floor(p.x / CEL), Math.floor(p.y / CEL), Math.floor(p.z / CEL)]
      for (let dx = -n; dx <= n; dx++)
        for (let dy = -n; dy <= n; dy++)
          for (let dz = -n; dz <= n; dz++)
            for (const [j, m] of grade.get(`${x + dx},${y + dy},${z + dz}`) ?? []) {
              if (j <= i) continue
              const b = todas[j]
              const folga = p.distanceTo(b.p[m]) - a.raio - b.raio
              if (folga >= MARGEM_MM || juntas(a.linha.id, p, b.linha.id, b.p[m], lista)) continue
              const chave = `${a.linha.id}|${b.linha.id}`
              const t = piores.get(chave)
              if (!t) piores.set(chave, { linha: a.linha.id, outra: b.linha.id, folgaMm: folga, ponto: [p.x, p.y, p.z].map(Math.round) as Toque['ponto'], s: Math.round(a.s[k]), amostras: 1 })
              else {
                t.amostras++
                if (folga < t.folgaMm) Object.assign(t, { folgaMm: folga, ponto: [p.x, p.y, p.z].map(Math.round), s: Math.round(a.s[k]) })
              }
            }
    })
  })
  return [...piores.values()]
}
