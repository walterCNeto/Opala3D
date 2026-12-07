/**
 * Lote 18: roda a MESMA geometria do navegador (src/acabamento_geom.ts) no node para
 *  - medir cada peça e gravar os limites (mm) em data/acabamento.json (lidos por tools/lote18.py para o "geo" de parts.json);
 *  - escrever blender/_check/acabamento_ext.glb, que o verificar_interferencias.py usa (não vai para o git nem para o site).
 * Uso: node tools/lote18_exportar.mjs   (node 22.6+ com tipos removidos: o .ts não pode ter enum nem namespace)
 */
import { Document, NodeIO } from '@gltf-transform/core'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { construir, limites } from '../src/acabamento_geom.ts'

const dados = JSON.parse(readFileSync('data/acabamento.json', 'utf-8'))
const malhas = JSON.parse(readFileSync('data/acabamento_malhas.json', 'utf-8'))
const lim = {}
const doc = new Document()
const buf = doc.createBuffer()
const cena = doc.createScene('acabamento')
const mats = {}
const material = (n) => (mats[n] ??= doc.createMaterial(n))
let total = 0

function no(nome, partes, extras = {}) {
  const malha = doc.createMesh(nome)
  for (const { material: m, geometria, grupo } of partes) {
    const pos = geometria.getAttribute('position')
    const idx = geometria.getIndex()
    const prim = doc.createPrimitive()
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(pos.array)).setBuffer(buf))
      .setMaterial(material(m))
    if (idx) prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(idx.array)).setBuffer(buf))
    else prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(Array.from({ length: pos.count }, (_, i) => i))).setBuffer(buf))
    if (grupo) prim.setExtras({ grupo })
    malha.addPrimitive(prim)
    total += (idx ? idx.count : pos.count) / 3
  }
  const n = doc.createNode(nome).setMesh(malha).setExtras(extras)
  cena.addChild(n)
}

for (const [id, forma] of Object.entries(dados.formas)) {
  const e = construir(forma, malhas, false)
  const L = limites(e)
  lim[id] = { min: L.min.map((v) => +v.toFixed(2)), max: L.max.map((v) => +v.toFixed(2)) }
  no(id, e, { curso: forma.curso ?? null })
  if (id.endsWith('_e')) no(id.slice(0, -2) + '_d', construir(forma, malhas, true), { curso: forma.curso ? [forma.curso[0], forma.curso[1], -forma.curso[2]] : null })
}
dados.limites = lim
writeFileSync('data/acabamento.json', JSON.stringify(dados) + '\n')
mkdirSync('blender/_check', { recursive: true })
await new NodeIO().write('blender/_check/acabamento_ext.glb', doc)
console.log(`${Object.keys(lim).length} formas medidas; ${Math.round(total)} triângulos; blender/_check/acabamento_ext.glb`)
