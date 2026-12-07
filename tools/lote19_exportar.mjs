/**
 * Lote 19: roda a MESMA geometria do navegador (src/acabamento_geom.ts + src/interior_transf.ts) no node para
 *  - medir cada peça do interior e gravar os limites (mm) em data/interior.json (lidos por tools/lote19.py);
 *  - escrever blender/_check/interior_ext.glb: cada peça em várias poses (nó "id@pose"), para o verificar_interferencias.py
 *    conferir os bancos nos extremos, o porta-luvas aberto, a alavanca nos cantos, o freio puxado e a manivela.
 * Uso: node tools/lote19_exportar.mjs
 */
import { Document, NodeIO } from '@gltf-transform/core'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { construir, limites } from '../src/acabamento_geom.ts'
import { matrizDoGrupo, animDoLado } from '../src/interior_transf.ts'

const dados = JSON.parse(readFileSync('data/interior.json', 'utf-8'))
const malhas = { v: [], t: [] }
const base = { banco_posicao: 0.5, banco_reclinacao: 0, portaluvas: 0, freio_mao: 0, cambio_lateral: 0.5, cambio_frente: 0.5 }
const POSES = {
  repouso: {},
  banco_frente: { banco_posicao: 1 },
  banco_tras: { banco_posicao: 0 },
  banco_tras_reclinado: { banco_posicao: 0, banco_reclinacao: 1 },
  banco_frente_reclinado: { banco_posicao: 1, banco_reclinacao: 1 },
  portaluvas_aberto: { portaluvas: 1 },
  freio_puxado: { freio_mao: 1 },
  cambio_cantos: { cambio_lateral: 1, cambio_frente: 1 },
  cambio_cantos2: { cambio_lateral: 0, cambio_frente: 0 },
  vidro_baixo: { 'vidro:porta_diant_e': 1, 'vidro:porta_tras_e': 1, 'vidro:porta_diant_d': 1, 'vidro:porta_tras_d': 1 },
}
const lim = {}
const doc = new Document()
const buf = doc.createBuffer()
const cena = doc.createScene('interior')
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
writeFileSync('data/interior.json', JSON.stringify(dados) + '\n')
mkdirSync('blender/_check', { recursive: true })
await new NodeIO().write('blender/_check/interior_ext.glb', doc)
console.log(`${Object.keys(lim).length} formas medidas; ${Math.round(total)} triângulos; blender/_check/interior_ext.glb`)
