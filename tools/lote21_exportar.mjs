/**
 * Lote 21: roda a MESMA geometria do navegador (src/acabamento_geom.ts + src/interior_transf.ts + src/eletrica21.ts) no node para
 *  - medir cada peça da elétrica e gravar os limites (mm) em data/eletrica21.json (lidos por tools/lote21.py);
 *  - escrever blender/_check/eletrica21_ext.glb: cada peça animada em várias poses (nó "id@pose"): tampa da caixa aberta, limpador no
 *    pé e no alto do curso, chave nas quatro posições, fusível queimado, pinos dos interruptores.
 * Uso: node tools/lote21_exportar.mjs
 */
import { Document, NodeIO } from '@gltf-transform/core'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { construir, limites } from '../src/acabamento_geom.ts'
import { matrizDoGrupo, animDoLado } from '../src/interior_transf.ts'
import { createServer } from 'vite'

// src/eletrica21.ts importa JSON e módulos sem extensão: o vite o carrega (sem abrir porta)
const servidor = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'silent' })
const { valorEletrica, fonteEletricaValida } = await servidor.ssrLoadModule('/src/eletrica21.ts')
await servidor.close()

const dados = JSON.parse(readFileSync('data/eletrica21.json', 'utf-8'))
// o acumulador do A/C é uma forma da mecânica (data/mecanica20.json): tools/lote20_exportar.mjs a mede e a leva ao mecanica20_ext.glb
const formas = dados.formas
const malhas = { v: [], t: [] }
const base = { chave: 'desligada', freio: false, re: false, porta: false, caixaFusiveis: 0, queimados: [], limpFase: 0, lavFase: 0, compressorAcoplado: false }
const POSES = {
  repouso: {},
  caixa_aberta: { caixaFusiveis: 1 },
  limpador_meio: { limpFase: 0.5 },
  limpador_quarto: { limpFase: 0.25 },
  limpador_tres_quartos: { limpFase: 0.75 },
  chave_acessorios: { chave: 'acessorios' },
  chave_ignicao: { chave: 'ignicao' },
  chave_partida: { chave: 'partida' },
  queimado: { queimados: [1, 2, 3, 4, 5, 6, 7, 8, 9] },
  freio_pisado: { freio: true },
  re_engatada: { re: true },
  porta_aberta: { porta: true },
  lavador: { lavFase: 0.3 },
}
const lim = {}
const doc = new Document()
const buf = doc.createBuffer()
const cena = doc.createScene('eletrica21')
const mats = {}
const material = (n) => (mats[n] ??= doc.createMaterial(n))
let total = 0

function no(nome, partes, anim, pose, extras) {
  const ctx = { ...base, ...POSES[pose] }
  const valor = (f) => {
    if (!fonteEletricaValida(f)) throw new Error('fonte desconhecida ' + f)
    return valorEletrica(f, ctx)
  }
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

for (const [id, forma] of Object.entries(formas)) {
  const lados = [[id, false]]
  if (id.endsWith('_e') && dados.espelhadas.includes(id)) lados.push([id.slice(0, -2) + '_d', true])
  for (const [nome, esp] of lados) {
    const e = construir(forma, malhas, esp)
    if (!esp) {
      const L = limites(e)
      lim[id] = { min: L.min.map((v) => +v.toFixed(2)), max: L.max.map((v) => +v.toFixed(2)) }
    }
    const anim = animDoLado(forma.anim, esp)
    const animado = !!anim && Object.keys(anim).length > 0
    // só as poses que mexem em alguma fonte da peça
    const fontes = new Set(Object.values(anim ?? {}).flatMap((a) => (a.transf ?? []).map((t) => t.fonte)))
    const poses = !animado ? ['repouso'] : Object.keys(POSES).filter((p) => p === 'repouso' || [...fontes].some((f) => {
      const v0 = valorEletrica(f, { ...base })
      const v1 = valorEletrica(f, { ...base, ...POSES[p] })
      return Math.abs(v1 - v0) > 1e-9
    }))
    for (const pose of poses) no(`${nome}@${pose}`, e, anim, pose, { base: nome })
  }
}
// o acumulador do A/C (forma da mecânica) leva o limite que o lote 20 mediu: o que não é forma deste arquivo fica como estava
dados.limites = { ...lim, ...Object.fromEntries(Object.entries(dados.limites ?? {}).filter(([id]) => !(id in dados.formas))) }
writeFileSync('data/eletrica21.json', JSON.stringify(dados) + '\n')
mkdirSync('blender/_check', { recursive: true })
await new NodeIO().write('blender/_check/eletrica21_ext.glb', doc)
console.log(`${Object.keys(lim).length} formas medidas; ${Math.round(total)} triângulos; blender/_check/eletrica21_ext.glb`)
