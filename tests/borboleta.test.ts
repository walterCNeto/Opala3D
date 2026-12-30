import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { Matrix4, Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { AUX_REPOUSO, CFG, posesAuxiliares } from '../src/auxiliares'
import { pecas } from '../src/data'
import { MM } from '../src/scene'

const stl = (id: string) => fileURLToPath(new URL(`../pecas_cad/out/${id}.stl`, import.meta.url))
const temStl = ['carb_borboleta_1', 'carb_borboleta_2', 'coletor_admissao'].every((id) => existsSync(stl(id)))

/** Vértices (mm, locais) e triângulos de um STL binário. */
function ler(id: string) {
  const b = readFileSync(stl(id))
  const n = b.readUInt32LE(80)
  const v = new Float64Array(n * 9)
  for (let t = 0; t < n; t++)
    for (let k = 0; k < 9; k++) v[t * 9 + k] = b.readFloatLE(84 + 50 * t + 12 + 12 * Math.floor(k / 3) + 4 * (k % 3))
  return { n, v }
}

/** Ponto dentro da malha fechada: paridade de cruzamentos de um raio (Möller–Trumbore, direção oblíqua para não bater em aresta). */
function dentro(malha: { n: number; v: Float64Array }, px: number, py: number, pz: number): boolean {
  const d = [0.3719, 0.5521, 0.7441]
  let cruza = 0
  const { v } = malha
  for (let t = 0; t < malha.n; t++) {
    const o = t * 9
    const e1 = [v[o + 3] - v[o], v[o + 4] - v[o + 1], v[o + 5] - v[o + 2]]
    const e2 = [v[o + 6] - v[o], v[o + 7] - v[o + 1], v[o + 8] - v[o + 2]]
    const h = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]]
    const a = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2]
    if (Math.abs(a) < 1e-12) continue
    const s = [px - v[o], py - v[o + 1], pz - v[o + 2]]
    const u = (s[0] * h[0] + s[1] * h[1] + s[2] * h[2]) / a
    if (u < 0 || u > 1) continue
    const q = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]]
    const w = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / a
    if (w < 0 || u + w > 1) continue
    if ((e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) / a > 0) cruza++
  }
  return cruza % 2 === 1
}

const pos = (id: string) => pecas.find((p) => p.id === id)!.geo.pos
const CARB = CFG.carburador
const PASSOS = 40

describe.skipIf(!temStl)('borboletas do carburador em todo o curso do acelerador', () => {
  // o corpo do describe roda mesmo com a suíte pulada: a leitura fica no beforeAll
  let coletor: ReturnType<typeof ler>
  beforeAll(() => {
    coletor = ler('coletor_admissao')
  })
  const [cx, cy, cz] = pos('coletor_admissao')
  const [bx, by, bz] = pos('carb_borboleta_1')
  const BASE = -37.5 // face de baixo do corpo do carburador (local), onde o duto começa
  const TOPO = 21

  for (const [id, x] of [['carb_borboleta_1', CARB.x_estagio[0]], ['carb_borboleta_2', CARB.x_estagio[1]]] as const) {
    it(`${id}: fica dentro do duto do carburador e não toca o coletor`, () => {
      const disco = ler(id)
      const ponto = new Vector3()
      let pior = Infinity
      for (let i = 0; i <= PASSOS; i++) {
        const m: Matrix4 = posesAuxiliares({ ...AUX_REPOUSO, acelerador: i / PASSOS }).get(id)!
        for (let k = 0; k < disco.n * 3; k++) {
          // do referencial da peça (origem em geo.pos) ao do carro, com a pose, e de volta a mm
          ponto.set(bx + disco.v[k * 3], by + disco.v[k * 3 + 1], bz + disco.v[k * 3 + 2]).multiplyScalar(MM).applyMatrix4(m).multiplyScalar(1 / MM)
          const [lx, ly, lz] = [ponto.x - bx, ponto.y - by, ponto.z - bz]
          // o eixo e a alavanca saem do duto pelos mancais: só conta o disco
          if (Math.abs(lz - CARB.z) > CARB.raio_duto) continue
          // dentro do duto: raio do cilindro vertical do estágio, entre a base e o topo
          const r = Math.hypot(lx - x, lz - CARB.z)
          pior = Math.min(pior, CARB.raio_duto - r)
          expect(r, `${id} a ${i / PASSOS}: fora do duto`).toBeLessThanOrEqual(CARB.raio_duto)
          expect(ly, `${id} a ${i / PASSOS}: abaixo do duto`).toBeGreaterThan(BASE)
          expect(ly, `${id} a ${i / PASSOS}: acima do duto`).toBeLessThan(TOPO)
          // só vale a pena testar o que está na altura do coletor
          if (ly + by < cy + 40 && dentro(coletor, ponto.x - cx, ponto.y - cy, ponto.z - cz)) expect.fail(`${id} entra no coletor com o acelerador em ${i / PASSOS}`)
        }
      }
      expect(pior).toBeGreaterThan(0)
    }, 60_000)
  }
})
