/**
 * Lote 19: mede, na lataria própria (public/models/lataria_paineis.glb), o que o interior precisa para se encostar nela:
 * a altura de baixo do teto numa grade (x, z), para o forro; grava data/interior_malhas.json.
 * Uso: node tools/lote19_malhas.mjs
 */
import { NodeIO } from '@gltf-transform/core'
import { KHRDracoMeshCompression } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { writeFileSync } from 'node:fs'

const io = new NodeIO().registerExtensions([KHRDracoMeshCompression]).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
const doc = await io.read('public/models/lataria_paineis.glb')

function pontos(nome) {
  const n = doc.getRoot().listNodes().find((x) => x.getName() === nome && x.getMesh())
  const W = n.getWorldMatrix()
  const out = []
  for (const p of n.getMesh().listPrimitives()) {
    const a = p.getAttribute('POSITION').getArray()
    for (let i = 0; i < a.length; i += 3) {
      const [x, y, z] = [a[i], a[i + 1], a[i + 2]]
      out.push([(W[0] * x + W[4] * y + W[8] * z + W[12]) * 1000, (W[1] * x + W[5] * y + W[9] * z + W[13]) * 1000, (W[2] * x + W[6] * y + W[10] * z + W[14]) * 1000])
    }
  }
  return out
}

const teto = pontos('teto')
const XS = [300, 170, 40, -90, -220, -350, -480, -610, -740, -870, -1000, -1130, -1260]
const ZS = [-640, -480, -320, -160, 0, 160, 320, 480, 640]
const baixo = (x, z) => {
  for (const raio of [90, 140, 200, 300]) {
    const q = teto.filter((p) => Math.hypot(p[0] - x, p[2] - z) < raio)
    if (q.length) return Math.min(...q.map((p) => p[1]))
  }
  throw new Error(`sem teto perto de ${x},${z}`)
}
const grade = XS.map((x) => ZS.map((z) => Math.round(baixo(x, z) * 10) / 10))
writeFileSync('data/interior_malhas.json', JSON.stringify({ versao: 1, teto: { x: XS, z: ZS, y_baixo: grade } }) + '\n')
console.log('teto: y de baixo', Math.min(...grade.flat()), '..', Math.max(...grade.flat()))
