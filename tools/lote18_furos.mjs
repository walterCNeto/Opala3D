/**
 * Lote 18: onde o painel corta-fogo é atravessado. Lê os glb das peças, corta cada uma pelo plano da chapa
 * (x entre FACE0 e FACE1) e grava a caixa da seção (y, z) em data/corta_fogo_furos.json; o gerar_estrutura.py
 * (build123d) abre o furo com folga e a coifa de borracha em volta.
 * Uso: node tools/lote18_furos.mjs
 */
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { readFileSync, writeFileSync } from 'node:fs'

const FACE0 = 638, FACE1 = 645 // mm: a chapa fica em x 640..643; o plano de corte é o do meio dela
const PECAS = ['coluna_direcao', 'pedal_freio', 'pedal_embreagem', 'cabo_embreagem', 'haste_servo', 'cabo_acelerador', 'pedal_acelerador']
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
const achados = {}
// poses do pedal (blender/_check/poses_chassi.json, de tools/poses_chassi.mjs): o furo cobre o curso inteiro
const POSES = {}
try {
  for (const c of JSON.parse(readFileSync('blender/_check/poses_chassi.json', 'utf-8')).freios)
    if (c.tipo === 'pedal') for (const [id, M] of Object.entries(c.poses)) if (id === 'pedal_freio') (POSES[id] ??= []).push(M)
} catch {}
for (const arq of ['opala.glb', 'opala_detalhe.glb']) {
  const doc = await io.readBinary(new Uint8Array(readFileSync(`public/models/${arq}`)))
  for (const n of doc.getRoot().listNodes()) {
    const m = n.getMesh()
    if (!m || !PECAS.includes(n.getName().replace(/__q$/, ''))) continue
    const W = n.getWorldMatrix()
    const pts = []
    for (const p of m.listPrimitives()) {
      const pos = p.getAttribute('POSITION'), idx = p.getIndices()
      const V = []
      for (let i = 0; i < pos.getCount(); i++) {
        const [x, y, z] = pos.getElement(i, [0, 0, 0])
        V.push([W[0] * x + W[4] * y + W[8] * z + W[12], W[1] * x + W[5] * y + W[9] * z + W[13], W[2] * x + W[6] * y + W[10] * z + W[14]].map((v) => v * 1000))
      }
      // pontos onde as arestas dos triângulos cruzam o plano x = (FACE0+FACE1)/2, em repouso e em cada pose do pedal
      const xc = (FACE0 + FACE1) / 2
      const nome = n.getName().replace(/__q$/, '')
      for (const M of [null, ...(POSES[nome] ?? [])]) {
        const U = M ? V.map(([x, y, z]) => [M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], M[2] * x + M[6] * y + M[10] * z + M[14]]) : V
        for (let i = 0; i < idx.getCount(); i += 3)
          for (let k = 0; k < 3; k++) {
            const a = U[idx.getScalar(i + k)], b = U[idx.getScalar(i + ((k + 1) % 3))]
            if ((a[0] - xc) * (b[0] - xc) < 0) {
              const t = (xc - a[0]) / (b[0] - a[0])
              pts.push([a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])])
            }
          }
      }
    }
    if (pts.length) (achados[n.getName().replace(/__q$/, '')] ??= []).push(...pts)
  }
}
// folga do furo (mm) além da seção da peça; o pedal de freio balança no curso, então o furo dele é um oblongo mais alto
const FOLGA = { coluna_direcao: [8, 8], cabo_embreagem: [8, 8], pedal_freio: [6, 6] }
const NOMES = { coluna_direcao: 'coluna de direção', cabo_embreagem: 'cabo da embreagem', pedal_freio: 'haste do pedal de freio' }
const saida = {}
const furos = []
for (const [id, pts] of Object.entries(achados)) {
  const ys = pts.map((p) => p[0]), zs = pts.map((p) => p[1])
  const sec = { y: [Math.min(...ys), Math.max(...ys)], z: [Math.min(...zs), Math.max(...zs)] }
  saida[id] = { y: sec.y.map((v) => +v.toFixed(1)), z: sec.z.map((v) => +v.toFixed(1)), pontos: pts.length }
  console.log(id, JSON.stringify(saida[id]))
  const [fy, fz] = FOLGA[id] ?? [8, 8]
  furos.push({
    peca: id,
    nome: NOMES[id] ?? id,
    centro_yz: [+((sec.y[0] + sec.y[1]) / 2).toFixed(1), +((sec.z[0] + sec.z[1]) / 2).toFixed(1)],
    semi_peca_yz: [+((sec.y[1] - sec.y[0]) / 2).toFixed(1), +((sec.z[1] - sec.z[0]) / 2).toFixed(1)],
    semi_furo_yz: [+((sec.y[1] - sec.y[0]) / 2 + fy).toFixed(1), +((sec.z[1] - sec.z[0]) / 2 + fz).toFixed(1)],
  })
}
writeFileSync('data/corta_fogo_furos.json', JSON.stringify({
  descricao: 'Seção de cada peça no plano do painel corta-fogo (mm, y e z do carro) e os furos com coifa que o painel leva; gerado por tools/lote18_furos.mjs',
  plano_x: (FACE0 + FACE1) / 2, chapa_x: [640, 643], coifa: { espessura_mm: 8, aba_mm: 7, folga_labio_mm: 1.5 }, secoes: saida, furos,
}, null, 1) + '\n')
