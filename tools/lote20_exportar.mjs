/**
 * Lote 20: roda a MESMA geometria do navegador (src/acabamento_geom.ts + src/interior_transf.ts) no node para
 *  - medir cada peça da mecânica e gravar os limites (mm) em data/mecanica20.json (lidos por tools/lote20.py);
 *  - escrever blender/_check/mecanica20_ext.glb: cada peça em várias poses (nó "id@pose"), para o verificar_interferencias.py
 *    conferir os bancos nos extremos, o porta-luvas aberto, a alavanca nos cantos, o freio puxado e a manivela.
 * Uso: node tools/lote20_exportar.mjs
 */
import { Document, NodeIO } from '@gltf-transform/core'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { construir, limites } from '../src/acabamento_geom.ts'
import { matrizDoGrupo, animDoLado } from '../src/interior_transf.ts'

const dados = JSON.parse(readFileSync('data/mecanica20.json', 'utf-8'))
const malhas = { v: [], t: [] }
const base = { boia_nivel: 0.5, fase_evaporador: 0, fase_motor: 0, fase_compressor: 0, termostato: 0, compressor_acoplado: 0 }
const POSES = {
  repouso: {},
  boia_vazia: { boia_nivel: 0 },
  boia_cheia: { boia_nivel: 1 },
  ventilador_ligado: { fase_evaporador: 0.25 },
  placa_aberta: { placa_traseira: 1 },
}
const lim = {}
const doc = new Document()
const buf = doc.createBuffer()
const cena = doc.createScene('mecanica20')
const mats = {}
const material = (n) => (mats[n] ??= doc.createMaterial(n))
let total = 0

function no(nome, partes, anim, pose, extras) {
  const valor = (f) => ({ ...base, ...POSES[pose] })[f] ?? 0
  const malha = doc.createMesh(nome)
  for (const { material: m, geometria, grupo } of partes) {
    const g = geometria.clone()
    const a = grupo && anim?.[grupo]?.transf
    if (a) g.applyMatrix4(matrizDoGrupo(a, valor))
    const pos = g.getAttribute('position')
    const idx = g.getIndex()
    const prim = doc.createPrimitive()
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(pos.array)).setBuffer(buf))
      .setMaterial(material(m))
    prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(idx ? idx.array : Array.from({ length: pos.count }, (_, i) => i))).setBuffer(buf))
    malha.addPrimitive(prim)
    total += (idx ? idx.count : pos.count) / 3
  }
  cena.addChild(doc.createNode(nome).setMesh(malha).setExtras({ ...extras, pose }))
}

for (const [id, forma] of Object.entries(dados.formas)) {
  const lados = [[id, false]]
  if (id.endsWith('_e')) lados.push([id.slice(0, -2) + '_d', true])
  for (const [nome, esp] of lados) {
    const e = construir(forma, malhas, esp)
    if (!esp) {
      const L = limites(e)
      lim[id] = { min: L.min.map((v) => +v.toFixed(2)), max: L.max.map((v) => +v.toFixed(2)) }
    }
    const anim = animDoLado(forma.anim, esp)
    const animado = !!anim && Object.keys(anim).length > 0
    for (const pose of animado ? Object.keys(POSES) : ['repouso']) no(`${nome}@${pose}`, e, anim, pose, { base: nome })
  }
}
dados.limites = lim
writeFileSync('data/mecanica20.json', JSON.stringify(dados) + '\n')
mkdirSync('blender/_check', { recursive: true })
await new NodeIO().write('blender/_check/mecanica20_ext.glb', doc)
console.log(`${Object.keys(lim).length} formas medidas; ${Math.round(total)} triângulos; blender/_check/mecanica20_ext.glb`)
