import { readFileSync, statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO } from '@gltf-transform/core'
import { KHRDracoMeshCompression } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Euler, Quaternion } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { pecas } from '../src/data'

const caminho = (arquivo: string) => fileURLToPath(new URL(`../public/models/${arquivo}`, import.meta.url))
const comGlb = pecas.filter((p) => p.glb)
const doNode = comGlb.filter((p) => p.glb_transform === 'node')

type NoGlb = { pos: number[]; rot: number[]; escala: number[]; temMalha: boolean }
const nodes = new Map<string, NoGlb>()

beforeAll(async () => {
  const io = new NodeIO()
    .registerExtensions([KHRDracoMeshCompression])
    .registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
  for (const arquivo of new Set(comGlb.map((p) => p.glb!.split('#')[0]))) {
    const doc = await io.readBinary(new Uint8Array(readFileSync(caminho(arquivo))))
    for (const n of doc.getRoot().listNodes())
      nodes.set(`${arquivo}#${n.getName()}`, {
        pos: n.getTranslation(),
        rot: n.getRotation(),
        escala: n.getScale(),
        temMalha: !!n.getMesh()?.listPrimitives().length,
      })
  }
}, 60_000)

describe('opala.glb', () => {
  it('todo id com glb tem um node com malha no arquivo (inclusive os _d)', () => {
    expect(comGlb.length).toBeGreaterThan(0)
    expect(comGlb.filter((p) => !nodes.get(p.glb!)?.temMalha).map((p) => p.id)).toEqual([])
    for (const p of doNode) expect(p.glb!.split('#')[1]).toBe(p.id)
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

  it('tem menos de 25 MB', () => {
    expect(statSync(caminho('opala.glb')).size).toBeLessThan(25 * 1024 * 1024)
  })
})
