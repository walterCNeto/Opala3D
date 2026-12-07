// Lote 16c: cadeias de cápsulas para as peças cuja caixa (geo.envelope) é folgada demais para o teste de folga das
// linhas: tubos de escapamento, coluna de direção e pedais (peças longas e diagonais). Para cada peça, fatia a malha
// do .glb ao longo do eixo mais longo da caixa e guarda, em cada fatia, o centro e o raio que cobre os vértices.
// Uso: node tools/lote16c_malhas.mjs    (escreve data/linhas_malhas.json; só lê os .glb e o parts.json)
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Matrix4, Quaternion, Vector3 } from 'three'

const raiz = (c) => fileURLToPath(new URL(`../${c}`, import.meta.url))
const PECAS = ['tubo_escape_diant', 'tubo_escape_tras', 'suportes_escape', 'coluna_direcao', 'pedal_freio', 'pedal_embreagem']
const FATIA_MM = 60

const parts = JSON.parse(readFileSync(raiz('data/parts.json'), 'utf-8'))
const todas = Object.fromEntries(parts.sistemas.flatMap((s) => s.pecas.map((p) => [p.id, p])))
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
const local = (n) => new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))
const malhas = (n, m = new Matrix4()) => [...(n.getMesh() ? [{ no: n, m }] : []), ...n.listChildren().flatMap((f) => malhas(f, m.clone().multiply(local(f))))]

const docs = new Map()
const saida = {}
for (const id of PECAS) {
  const [arquivo, no] = todas[id].glb.split('#')
  if (!docs.has(arquivo)) docs.set(arquivo, await io.readBinary(new Uint8Array(readFileSync(raiz(`public/models/${arquivo}`)))))
  const n = docs.get(arquivo).getRoot().listNodes().find((x) => x.getName() === no)
  const v = []
  for (const { no: nn, m } of malhas(n))
    for (const p of nn.getMesh().listPrimitives()) {
      const a = p.getAttribute('POSITION')
      const total = local(n).multiply(m)
      for (let i = 0; i < a.getCount(); i++) v.push(new Vector3(...a.getElement(i, [0, 0, 0])).applyMatrix4(total))
    }
  // glb em metros; as linhas usam mm
  for (const p of v) p.multiplyScalar(1000)
  // eixo principal (PCA, iteração de potência na covariância) e fatias de FATIA_MM ao longo dele
  const media = v.reduce((s, p) => s.add(p), new Vector3()).divideScalar(v.length)
  const cov = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
  for (const p of v) {
    const d = p.clone().sub(media).toArray()
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) cov[i][j] += d[i] * d[j]
  }
  let eixo = new Vector3(1, 0.3, 0.2).normalize()
  for (let k = 0; k < 60; k++) {
    const [x, y, z] = eixo.toArray()
    eixo = new Vector3(...cov.map((l) => l[0] * x + l[1] * y + l[2] * z)).normalize()
  }
  const t = v.map((p) => p.clone().sub(media).dot(eixo))
  const [min, max] = [Math.min(...t), Math.max(...t)]
  const fatias = Math.max(1, Math.round((max - min) / FATIA_MM))
  const cadeia = []
  for (let k = 0; k < fatias; k++) {
    const lo = min + ((max - min) * k) / fatias
    const hi = min + ((max - min) * (k + 1)) / fatias
    const dentro = v.filter((_, i) => t[i] >= lo && t[i] <= hi)
    if (!dentro.length) continue
    // o centro da fatia no meio dela ao longo do eixo e na média dos vértices no plano perpendicular
    const c = dentro.reduce((s, p) => s.add(p), new Vector3()).divideScalar(dentro.length)
    const tc = c.clone().sub(media).dot(eixo)
    c.addScaledVector(eixo, (lo + hi) / 2 - tc)
    const raio = Math.max(...dentro.map((p) => p.clone().sub(c).sub(eixo.clone().multiplyScalar(p.clone().sub(c).dot(eixo))).length()))
    cadeia.push({ centro: c.toArray().map((x) => Math.round(x * 10) / 10), raio: Math.round(raio * 10) / 10, meia: Math.round(((hi - lo) / 2) * 10) / 10 })
  }
  saida[id] = { eixo: eixo.toArray().map((x) => Math.round(x * 1000) / 1000), cadeia }
  console.log(id, 'fatias', cadeia.length, 'raio máx', Math.max(...cadeia.map((c) => c.raio)), 'eixo', eixo.toArray().map((x) => x.toFixed(2)).join(','))
}
writeFileSync(raiz('data/linhas_malhas.json'), JSON.stringify({ gerado_por: 'tools/lote16c_malhas.mjs', fatia_mm: FATIA_MM, pecas: saida }, null, 1) + '\n')
