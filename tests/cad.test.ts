import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { pecas, type Geo } from '../src/data'

const raiz = (caminho: string) => fileURLToPath(new URL(`../pecas_cad/${caminho}`, import.meta.url))
const stls = existsSync(raiz('out')) ? readdirSync(raiz('out')).filter((a) => a.endsWith('.stl')) : []
const scripts = readdirSync(raiz('.'))
  .filter((a) => a.endsWith('.py') && !a.startsWith('_') && a !== 'gerar_todas.py')
  .map((a) => a.slice(0, -3))
const TOLERANCIA = 0.05

/** Caixa local (mm) em que a malha tem de caber: geo.envelope ou a própria forma. */
function envelope(g: Geo): { dim: number[]; centro: number[] } {
  if (g.envelope) return { dim: g.envelope.dim, centro: g.envelope.centro ?? [0, 0, 0] }
  const dim = g.tipo === 'box' ? g.dim! : [2 * g.r!, g.tipo === 'cyl' ? g.h! : 2 * g.r!, 2 * g.r!]
  return { dim, centro: [0, 0, 0] }
}

/** STL binário: cabeçalho de 80 bytes, contagem e 50 bytes por triângulo. */
function ler(arquivo: string) {
  const b = readFileSync(raiz(`out/${arquivo}`))
  const n = b.readUInt32LE(80)
  expect(b.length, `${arquivo}: tamanho`).toBe(84 + 50 * n)
  const tris = Array.from({ length: n }, (_, t) =>
    [1, 2, 3].map((k) => [0, 4, 8].map((o) => b.readFloatLE(84 + 50 * t + 12 * k + o))),
  )
  return { cabecalho: b.subarray(0, 80).toString('latin1').replace(/\0+$/, ''), tris }
}

/** Arestas orientadas que não têm exatamente um par no sentido oposto, e o volume com sinal. */
function topologia(tris: number[][][]) {
  const arestas = new Map<string, number>()
  let volume = 0
  for (const t of tris) {
    const v = t.map((p) => p.map((c) => c.toFixed(3)).join(','))
    v.forEach((a, i) => {
      const chave = `${a}>${v[(i + 1) % 3]}`
      arestas.set(chave, (arestas.get(chave) ?? 0) + 1)
    })
    const [a, b, c] = t
    volume +=
      (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
  }
  const abertas = [...arestas].filter(([k, n]) => n !== 1 || arestas.get(k.split('>').reverse().join('>')) !== 1)
  return { abertas: abertas.length, volume }
}

// pecas_cad/out fica fora do git: sem ele (python pecas_cad/gerar_todas.py) não há o que conferir
describe.skipIf(!stls.length)('STL das peças paramétricas', () => {
  it('há um STL para cada script', () => {
    expect(stls.map((a) => a.slice(0, -4)).sort()).toEqual(scripts.sort())
  })

  it.each(stls)('%s: id certo, malha manifold e dentro do envelope de geo', (arquivo) => {
    const id = arquivo.slice(0, -4)
    // várias peças podem usar a mesma malha (campo "malha")
    const usam = pecas.filter((p) => (p.malha ?? p.id) === id)
    expect(usam.length, `${id} não é usado no parts.json`).toBeGreaterThan(0)
    const { cabecalho, tris } = ler(arquivo)
    expect(cabecalho).toBe(`opala3d ${id}`)

    const { abertas, volume } = topologia(tris)
    expect(abertas).toBe(0)
    expect(volume, 'normais para fora').toBeGreaterThan(0)

    const pontos = tris.flat()
    for (const peca of usam) {
      const { dim, centro } = envelope(peca.geo)
      const copias = peca.instancias?.map((c) => c.pos) ?? [[0, 0, 0]]
      for (let i = 0; i < 3; i++) {
        const min = pontos.reduce((m, p) => Math.min(m, p[i]), Infinity) + Math.min(...copias.map((c) => c[i]))
        const max = pontos.reduce((m, p) => Math.max(m, p[i]), -Infinity) + Math.max(...copias.map((c) => c[i]))
        const folga = TOLERANCIA * dim[i]
        expect(min, `${peca.id} eixo ${i}: mínimo`).toBeGreaterThanOrEqual(centro[i] - dim[i] / 2 - folga)
        expect(max, `${peca.id} eixo ${i}: máximo`).toBeLessThanOrEqual(centro[i] + dim[i] / 2 + folga)
        // menor que isso o gerar_pecas.py esticaria a malha
        expect(max - min, `${peca.id} eixo ${i}: tamanho`).toBeGreaterThanOrEqual(dim[i] - folga)
      }
    }
  })
})
