/** Quiz "Monte o sistema": regras puras. A ordem de montagem vem de data/montagem.json. */
import { Euler, Matrix4, Vector3 } from 'three'
import dados from '../data/montagem.json'
import { pecas, type Peca } from './data'
import { embaralhar, type Sorte } from './quiz'

export type Montagem = {
  id: string
  nome: string
  /** peças que já estão no lugar, para servir de referência */
  base: string[]
  /** peças a montar, em passos; dentro de um passo a ordem é livre */
  passos: string[][]
}

export const montagens = dados as Montagem[]
export const montagemPorId = new Map(montagens.map((m) => [m.id, m]))
export const pecaPorId = new Map(pecas.map((p) => [p.id, p]))
export const pecasDe = (m: Montagem) => m.passos.flat()
export const nomeDe = (id: string) => pecaPorId.get(id)!.nome

/** Distância (mm) do lugar certo em que a peça encaixa. */
export const RAIO_ENCAIXE = 150
export const encaixa = (desvio: readonly number[]) => Math.hypot(...desvio) <= RAIO_ENCAIXE

/** Peças de passos anteriores que ainda faltam para `id` poder entrar. */
export function faltamAntes(m: Montagem, id: string, colocadas: readonly string[]) {
  const passo = m.passos.findIndex((p) => p.includes(id))
  return m.passos.slice(0, passo).flat().filter((x) => !colocadas.includes(x))
}

/** Peças que podem ser montadas agora (as do primeiro passo incompleto). */
export function proximas(m: Montagem, colocadas: readonly string[]) {
  for (const passo of m.passos) {
    const faltam = passo.filter((id) => !colocadas.includes(id))
    if (faltam.length) return faltam
  }
  return []
}

const lista = (ids: string[]) => {
  const nomes = ids.slice(0, 3).map(nomeDe)
  return nomes.join(', ') + (ids.length > 3 ? ` e mais ${ids.length - 3}` : '')
}

/** Dica sobre a peça na mão: o que falta antes dela, ou o que vem depois. */
export function dicaDe(m: Montagem, id: string, colocadas: readonly string[]) {
  const faltam = faltamAntes(m, id, colocadas)
  if (faltam.length) return `${nomeDe(id)}: antes desta peça vem ${lista(faltam)}.`
  const passo = m.passos.findIndex((p) => p.includes(id))
  const depois = m.passos[passo + 1]
  return depois ? `${nomeDe(id)}: esta peça vem antes de ${lista(depois)}.` : `${nomeDe(id)}: é do último passo.`
}

const RAD = Math.PI / 180

/** Centro e meias dimensões (mm, referencial do carro) da caixa da peça. */
export function caixaDe({ geo }: Pick<Peca, 'geo'>) {
  const dim = geo.envelope?.dim ?? (geo.tipo === 'box' ? geo.dim! : geo.tipo === 'cyl' ? [2 * geo.r!, geo.h!, 2 * geo.r!] : [2 * geo.r!, 2 * geo.r!, 2 * geo.r!])
  const [rx, ry, rz] = geo.rot ?? [0, 0, 0]
  const giro = new Matrix4().makeRotationFromEuler(new Euler(rx * RAD, ry * RAD, rz * RAD))
  const e = giro.elements
  const m = dim.map((d) => d / 2)
  const meio = [0, 1, 2].map((i) => Math.abs(e[i]) * m[0] + Math.abs(e[4 + i]) * m[1] + Math.abs(e[8 + i]) * m[2])
  const centro = new Vector3(...(geo.envelope?.centro ?? [0, 0, 0])).applyMatrix4(giro).add(new Vector3(...geo.pos))
  return { centro: centro.toArray(), meio: meio as [number, number, number] }
}

export type Vetor = [number, number, number]

/** Onde as peças começam: ao lado esquerdo do carro, no chão, em fileiras. */
export const BORDA_Z = -1250
const FILEIRA_X = 2600
const FOLGA = 120

/** Deslocamento (mm) de cada peça, do lugar dela até o lugar em que fica espalhada. */
export function espalhar(ids: string[], sorte: Sorte = Math.random): Record<string, Vetor> {
  const caixas = ids.map((id) => ({ id, ...caixaDe(pecaPorId.get(id)!) }))
  const meioX = caixas.reduce((s, c) => s + c.centro[0], 0) / caixas.length
  const out: Record<string, Vetor> = {}
  let x = 0
  let z = BORDA_Z
  let fundo = 0
  for (const c of embaralhar(caixas, sorte)) {
    const largura = 2 * c.meio[0]
    if (x && x + largura > FILEIRA_X) {
      x = 0
      z -= fundo + FOLGA
      fundo = 0
    }
    const destino: Vetor = [meioX - FILEIRA_X / 2 + x + c.meio[0], c.meio[1] + 20, z - c.meio[2]]
    out[c.id] = destino.map((v, i) => v - c.centro[i]) as Vetor
    x += largura + FOLGA
    fundo = Math.max(fundo, 2 * c.meio[2])
  }
  return out
}

const CHAVE = 'opala3d.montagem.'

export function lerTempo(id: string): number | null {
  try {
    const v = Number(localStorage.getItem(CHAVE + id))
    return v > 0 ? v : null
  } catch {
    return null
  }
}

export function guardarTempo(id: string, ms: number) {
  try {
    localStorage.setItem(CHAVE + id, String(Math.round(ms)))
  } catch {
    // sem armazenamento (modo privado): o tempo só não fica guardado
  }
}
