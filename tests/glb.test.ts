import { existsSync, readFileSync, statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO } from '@gltf-transform/core'
import { KHRDracoMeshCompression } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Euler, Quaternion } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { pecas } from '../src/data'

const caminho = (arquivo: string) => fileURLToPath(new URL(`../public/models/${arquivo}`, import.meta.url))
// carroceria.glb deriva de um modelo licenciado e fica fora do git: sem ele o app usa o placeholder
const temCarroceria = existsSync(caminho('carroceria.glb'))
const comGlb = pecas.filter((p) => p.glb && (temCarroceria || !p.glb.startsWith('carroceria.glb#')))
const doNode = comGlb.filter((p) => p.glb_transform === 'node')

type NoGlb = { pos: number[]; rot: number[]; escala: number[]; temMalha: boolean; filhos: string[]; copias: number[][]; materiais: string[]; min: number[]; max: number[]; tris: number }
const nodes = new Map<string, NoGlb>()

beforeAll(async () => {
  const io = new NodeIO()
    .registerExtensions([KHRDracoMeshCompression])
    .registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
  for (const arquivo of new Set([...comGlb.map((p) => p.glb!.split('#')[0]), 'lataria.glb'])) {
    const doc = await io.readBinary(new Uint8Array(readFileSync(caminho(arquivo))))
    for (const n of doc.getRoot().listNodes()) {
      // peça com instâncias: um node sem malha e um filho por cópia
      const filhos = n.listChildren()
      const partes = n.getMesh() ? [{ no: n, desl: [0, 0, 0] }] : filhos.map((f) => ({ no: f, desl: f.getTranslation() }))
      const prims = partes.flatMap(({ no, desl }) =>
        (no.getMesh()?.listPrimitives() ?? []).map((p) => ({ p, desl })),
      )
      const limites = prims.map(({ p, desl }) => {
        const a = p.getAttribute('POSITION')!
        return { min: a.getMin([]).map((v, i) => v + desl[i]), max: a.getMax([]).map((v, i) => v + desl[i]) }
      })
      const t = n.getTranslation()
      nodes.set(`${arquivo}#${n.getName()}`, {
        pos: n.getTranslation(),
        rot: n.getRotation(),
        escala: n.getScale(),
        temMalha: prims.length > 0,
        materiais: prims.map(({ p }) => p.getMaterial()?.getName() ?? ''),
        filhos: filhos.map((f) => f.getName()),
        copias: filhos.map((f) => f.getTranslation()),
        // caixa no referencial do carro (os nodes não têm escala; a carroceria também não tem rotação)
        min: t.map((v, i) => v + Math.min(...limites.map((l) => l.min[i]))),
        max: t.map((v, i) => v + Math.max(...limites.map((l) => l.max[i]))),
        tris: prims.reduce((s, { p }) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0),
      })
    }
  }
}, 60_000)

describe('modelos glb', () => {
  it('todo id com glb tem um node com malha no arquivo (inclusive os _d)', () => {
    expect(comGlb.length).toBeGreaterThan(0)
    expect(comGlb.filter((p) => !nodes.get(p.glb!)?.temMalha).map((p) => p.id)).toEqual([])
    for (const p of doNode) expect(p.glb!.split('#')[1]).toBe(p.id)
  })

  it('peça com instâncias tem um filho por cópia, na posição dela', () => {
    const grupos = doNode.filter((p) => p.instancias)
    expect(grupos.length).toBeGreaterThan(0)
    for (const p of grupos) {
      const { copias } = nodes.get(p.glb!)!
      expect(copias.length, p.id).toBe(p.instancias!.length)
      const xs = copias.map((c) => c[0]).sort((a, b) => a - b)
      p.instancias!.map((i) => i.pos[0] / 1000).sort((a, b) => a - b).forEach((x, k) => expect(xs[k]).toBeCloseTo(x, 5))
    }
  })

  it('transformação dos nodes segue a convenção de eixos do app', () => {
    for (const p of doNode) {
      const n = nodes.get(p.glb!)!
      p.geo.pos.forEach((v, i) => expect(n.pos[i], `${p.id} pos[${i}]`).toBeCloseTo(v / 1000, 5))
      const [x, y, z] = (p.geo.rot ?? [0, 0, 0]).map((g) => (g * Math.PI) / 180)
      const esperado = new Quaternion().setFromEuler(new Euler(x, y, z))
      expect(Math.abs(esperado.dot(new Quaternion().fromArray(n.rot))), `${p.id} rot`).toBeCloseTo(1, 5)
      n.escala.forEach((s) => expect(s, `${p.id} escala`).toBeCloseTo(1, 5))
    }
  })

  it('estrutura e chapas de suporte em grafite, distintas da lataria', () => {
    const materiais = (id: string) => nodes.get(`opala.glb#${id}`)!.materiais
    for (const id of ['longarina_e', 'longarina_d', 'travessa_diant', 'assoalho', 'assoalho_tras'])
      expect(materiais(id), id).toEqual(['fundo_grafite'])
    for (const id of ['barra_estab_diant', 'suportes_escape', 'braco_intermediario']) {
      expect(materiais(id), id).toContain('fundo_grafite')
      expect(materiais(id).length, id).toBeGreaterThan(1)
    }
  })

  it('opala.glb tem menos de 25 MB', () => {
    expect(statSync(caminho('opala.glb')).size).toBeLessThan(25 * 1024 * 1024)
  })
})

describe('lataria.glb', () => {
  const lataria = () => nodes.get('lataria.glb#monobloco')!

  it('node monobloco com um filho por grupo, sem deslocamento, na posição da geo', () => {
    const n = lataria()
    expect(n.filhos.sort()).toEqual(
      ['borrachas', 'caixas_roda', 'cromados', 'interior', 'janelas', 'lanternas', 'lataria', 'setas', 'vidros'])
    for (const c of n.copias) expect(c).toEqual([0, 0, 0])
    const { pos } = pecas.find((p) => p.id === 'monobloco')!.geo
    pos.forEach((v, i) => expect(n.pos[i]).toBeCloseTo(v / 1000, 5))
    expect(n.materiais.sort()).toEqual(
      ['borracha_preta', 'cromado', 'fundo_caixa_roda', 'interior_cinza_fosco', 'lanterna_ambar', 'lanterna_vermelha',
        'pintura_preta_metalica', 'vidro_escuro', 'vidro_janela'])
  })

  it('nas cotas do veículo', () => {
    const n = lataria()
    expect(n.min[0]).toBeCloseTo(-2.6585, 2) // balanço traseiro
    expect(n.max[0]).toBeCloseTo(2.1855, 2) // balanço dianteiro
    expect(n.max[1]).toBeCloseTo(1.388, 2)
    expect(n.max[2]).toBeCloseTo(-n.min[2], 2)
    expect(n.max[2] - n.min[2]).toBeGreaterThan(1.766) // retrovisores para fora
    expect(n.max[2] - n.min[2]).toBeLessThan(2.05)
  })

  it('malha leve, versionada no git', () => {
    expect(lataria().tris).toBeGreaterThan(10_000)
    expect(lataria().tris).toBeLessThanOrEqual(45_000)
    expect(statSync(caminho('lataria.glb')).size).toBeLessThan(1024 * 1024)
  })
})

describe.skipIf(!temCarroceria)('carroceria.glb', () => {
  it('node monobloco nas dimensões do veículo e com ~120 mil triângulos', () => {
    const n = nodes.get('carroceria.glb#monobloco')!
    expect(n.min[0]).toBeCloseTo(-2.6585, 2) // traseira
    expect(n.max[0]).toBeCloseTo(2.1855, 2) // frente
    expect(n.max[1]).toBeCloseTo(1.388, 2) // teto
    expect(n.max[2] - n.min[2]).toBeGreaterThan(1.766) // lataria + retrovisores
    expect(n.max[2] - n.min[2]).toBeLessThan(2.05)
    expect(n.tris).toBeGreaterThan(100_000)
    expect(n.tris).toBeLessThan(130_000)
  })
})
