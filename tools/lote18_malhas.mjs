/**
 * Lote 18: tira da lataria própria (public/models/lataria.glb, CC BY) o que o acabamento externo precisa:
 *  - a superfície de cada vidro (pára-brisa, vigia, vidros das portas E; o D é o espelho), com o vidro da porta dividido no
 *    quebra-vento (dianteira) e no vidro fixo (traseira);
 *  - os contornos das aberturas (bordas das chapas do capô, da tampa e das portas e as bordas dos vidros), onde correm as borrachas.
 * Saída: data/acabamento_malhas.json (mm, referencial do carro; só o lado E, o D é o espelho z -> -z).
 * Uso: node tools/lote18_malhas.mjs
 */
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { readFileSync, writeFileSync } from 'node:fs'

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
const doc = await io.readBinary(new Uint8Array(readFileSync('public/models/lataria.glb')))
const r1 = (v) => Math.round(v * 10) / 10

/** Malha de um node em mm do carro: { v: [[x,y,z]], t: [[a,b,c]] } */
function malha(nome) {
  const n = doc.getRoot().listNodes().find((x) => x.getName() === nome && x.getMesh())
  if (!n) throw new Error('sem o node ' + nome)
  const W = n.getWorldMatrix()
  const v = [], t = []
  for (const p of n.getMesh().listPrimitives()) {
    const base = v.length
    const pos = p.getAttribute('POSITION'), idx = p.getIndices()
    for (let i = 0; i < pos.getCount(); i++) {
      const [x, y, z] = pos.getElement(i, [0, 0, 0])
      v.push([W[0] * x + W[4] * y + W[8] * z + W[12], W[1] * x + W[5] * y + W[9] * z + W[13], W[2] * x + W[6] * y + W[10] * z + W[14]].map((a) => a * 1000))
    }
    for (let i = 0; i < idx.getCount(); i += 3) t.push([base + idx.getScalar(i), base + idx.getScalar(i + 1), base + idx.getScalar(i + 2)])
  }
  return { v, t }
}

/** Solda vértices coincidentes (tol mm) e descarta triângulos degenerados. */
function soldar({ v, t }, tol = 0.05) {
  const chave = (p) => p.map((a) => Math.round(a / tol)).join(',')
  const mapa = new Map(), novo = [], ref = []
  v.forEach((p, i) => {
    const k = chave(p)
    if (!mapa.has(k)) { mapa.set(k, novo.length); novo.push(p) }
    ref[i] = mapa.get(k)
  })
  const tt = t.map((q) => q.map((i) => ref[i])).filter(([a, b, c]) => a !== b && b !== c && a !== c)
  return { v: novo, t: tt }
}

/** Componentes conexas (por vértice) → lista de malhas. */
function componentes(m) {
  const par = m.v.map((_, i) => i)
  const f = (a) => { while (par[a] !== a) { par[a] = par[par[a]]; a = par[a] } return a }
  for (const q of m.t) { par[f(q[0])] = f(q[1]); par[f(q[1])] = f(q[2]) }
  const grupos = new Map()
  m.t.forEach((q) => { const r = f(q[0]); (grupos.get(r) ?? grupos.set(r, []).get(r)).push(q) })
  return [...grupos.values()].map((tris) => compactar(m, tris))
}
function compactar(m, tris) {
  const novo = new Map(), v = []
  const t = tris.map((q) => q.map((i) => { if (!novo.has(i)) { novo.set(i, v.length); v.push(m.v[i]) } return novo.get(i) }))
  return { v, t }
}

/** Corta a malha pelo plano x = xc; devolve a parte com x >= xc (lado = 1) ou x <= xc (lado = -1). */
function cortarX(m, xc, lado) {
  const v = [...m.v], t = []
  const dentro = (p) => (lado > 0 ? p[0] >= xc : p[0] <= xc)
  const meio = (a, b) => {
    const s = (xc - a[0]) / (b[0] - a[0])
    v.push([xc, a[1] + s * (b[1] - a[1]), a[2] + s * (b[2] - a[2])])
    return v.length - 1
  }
  for (const [a, b, c] of m.t) {
    const idx = [a, b, c]
    const d = idx.map((i) => dentro(v[i]))
    const n = d.filter(Boolean).length
    if (n === 3) t.push(idx)
    else if (n === 0) continue
    else {
      // poligono recortado (Sutherland–Hodgman) e triangulado em leque
      const poli = []
      for (let k = 0; k < 3; k++) {
        const i = idx[k], j = idx[(k + 1) % 3]
        if (dentro(v[i])) poli.push(i)
        if (dentro(v[i]) !== dentro(v[j])) poli.push(meio(v[i], v[j]))
      }
      for (let k = 1; k + 1 < poli.length; k++) t.push([poli[0], poli[k], poli[k + 1]])
    }
  }
  return soldar(compactar({ v, t }, t))
}

/** Laços de borda (arestas que só um triângulo usa), ordenados. */
function lacos(m) {
  const cont = new Map()
  for (const [a, b, c] of m.t) for (const [i, j] of [[a, b], [b, c], [c, a]]) {
    const k = i < j ? `${i}_${j}` : `${j}_${i}`
    const e = cont.get(k) ?? { i: Math.min(i, j), j: Math.max(i, j), n: 0, dir: [i, j] }
    e.n++
    cont.set(k, e)
  }
  const prox = new Map()
  for (const e of cont.values()) if (e.n === 1) {
    const [i, j] = e.dir
    ;(prox.get(i) ?? prox.set(i, []).get(i)).push(j)
  }
  const usados = new Set(), saida = []
  for (const ini of prox.keys()) {
    if (usados.has(ini)) continue
    const laco = [ini]
    usados.add(ini)
    let at = ini
    for (;;) {
      const prox_ = (prox.get(at) ?? []).find((j) => !usados.has(j) || j === ini)
      if (prox_ === undefined || prox_ === ini) break
      laco.push(prox_)
      usados.add(prox_)
      at = prox_
    }
    if (laco.length > 3) saida.push(laco.map((i) => m.v[i]))
  }
  return saida
}
const comprimento = (pts) => pts.reduce((s, p, i) => s + Math.hypot(...p.map((a, k) => a - pts[(i + 1) % pts.length][k])), 0)
const maior = (ls) => ls.sort((a, b) => comprimento(b) - comprimento(a))[0]
const caixa = (pts) => ({ min: [0, 1, 2].map((k) => r1(Math.min(...pts.map((p) => p[k])))), max: [0, 1, 2].map((k) => r1(Math.max(...pts.map((p) => p[k])))) })
const arred = (pts) => pts.map((p) => p.map(r1))
const arredMalha = (m) => ({ v: m.v.map((p) => p.map(r1)), t: m.t })

// ---- vidros
const janelas = soldar(malha('janelas'))
const [a, b] = componentes(janelas).sort((p, q) => p.v[0][0] - q.v[0][0])
const [vigia, parabrisa] = [a, b]
const portaD = soldar(malha('porta_diant_e__janelas'))
const portaT = soldar(malha('porta_tras_e__janelas'))
const GAP = 4 // mm de montante entre o quebra-vento e o vidro da porta
const XQ = 262 // mm: onde o quebra-vento começa (o vidro da porta dianteira vai de -321 a 477)
const XF = -1010 // mm: o vidro fixo da porta traseira fica atrás disto
const vidros = {
  parabrisa: parabrisa,
  vigia: vigia,
  porta_diant_e: cortarX(portaD, XQ - GAP / 2, -1),
  quebravento_e: cortarX(portaD, XQ + GAP / 2, 1),
  porta_tras_e: cortarX(portaT, XF + GAP / 2, 1),
  fixo_tras_e: cortarX(portaT, XF - GAP / 2, -1),
}
const saida = { descricao: 'Superfícies dos vidros e contornos das aberturas, extraídos de public/models/lataria.glb por tools/lote18_malhas.mjs (mm, x frente, y cima, +z direita; só o lado E, o D é o espelho).', vidros: {}, contornos: {} }
for (const [k, m] of Object.entries(vidros)) {
  saida.vidros[k] = arredMalha(m)
  const c = maior(lacos(m))
  saida.contornos['vidro_' + k] = arred(c)
  console.log('vidro', k, 'verts', m.v.length, 'tris', m.t.length, 'laço', c.length, JSON.stringify(caixa(m.v)))
}
// ---- bordas das chapas que abrem
for (const [chave, nome] of [['capo', 'capo__lataria'], ['tampa', 'tampa_porta_malas__lataria'], ['porta_diant_e', 'porta_diant_e__lataria'], ['porta_tras_e', 'porta_tras_e__lataria']]) {
  const m = soldar(malha(nome))
  const ls = lacos(m)
  const c = maior(ls)
  saida.contornos['borda_' + chave] = arred(c)
  console.log('borda', chave, 'laços', ls.length, 'pontos', c.length, 'compr', Math.round(comprimento(c)), JSON.stringify(caixa(c)))
}
// ---- âncoras: onde as peças de acabamento assentam na chapa (raio contra a lataria; ponto e normal)
function raio(m, o, d) {
  let melhor = null
  const sub = (a, b) => a.map((x, i) => x - b[i])
  const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
  for (const [i, j, k] of m.t) {
    const [A, B, C] = [m.v[i], m.v[j], m.v[k]]
    const e1 = sub(B, A), e2 = sub(C, A), h = cruz(d, e2), a = dot(e1, h)
    if (Math.abs(a) < 1e-9) continue
    const f = 1 / a, sv = sub(o, A), u = f * dot(sv, h)
    if (u < 0 || u > 1) continue
    const q = cruz(sv, e1), v = f * dot(d, q)
    if (v < 0 || u + v > 1) continue
    const t = f * dot(e2, q)
    if (t > 0 && (!melhor || t < melhor.t)) {
      const n = cruz(e1, e2), l = Math.hypot(...n)
      melhor = { t, p: o.map((x, c) => x + t * d[c]), n: n.map((x) => x / l) }
    }
  }
  return melhor
}
const lataria = soldar(malha('lataria'))
const portaD_ = soldar(malha('porta_diant_e__lataria'))
const portaT_ = soldar(malha('porta_tras_e__lataria'))
const ancoras = {}
function ancora(nome, m, o, d) {
  const r = raio(m, o, d)
  if (!r) throw new Error('âncora sem acerto: ' + nome)
  const n = r.n[0] * d[0] + r.n[1] * d[1] + r.n[2] * d[2] > 0 ? r.n.map((x) => -x) : r.n
  ancoras[nome] = { p: r.p.map(r1), n: n.map((x) => Math.round(x * 1000) / 1000) }
  console.log('âncora', nome, JSON.stringify(ancoras[nome]))
}
// pelo lado de fora (-z) até a chapa da porta; de cima até o pára-lama direito (antena)
ancora('macaneta_diant_e', portaD_, [-230, 880, -1100], [0, 0, 1])
ancora('macaneta_tras_e', portaT_, [-1120, 880, -1100], [0, 0, 1])
ancora('retrovisor_e', portaD_, [560, 905, -1100], [0, 0, 1])
ancora('antena', lataria, [1150, 1500, 700], [0, -1, 0])
ancora('grade_curvao', lataria, [765, 1500, 0], [0, -1, 0])

// ---- borda do teto (calhas): para cada faixa de x, o ponto mais para fora (z mínimo) da chapa do teto, no lado E
const docP = await io.readBinary(new Uint8Array(readFileSync('public/models/lataria_paineis.glb')))
{
  const pts = []
  const visita = (nd) => {
    const m = nd.getMesh()
    if (m) {
      const W = nd.getWorldMatrix()
      for (const p of m.listPrimitives()) {
        const pos = p.getAttribute('POSITION')
        for (let i = 0; i < pos.getCount(); i++) {
          const [x, y, z] = pos.getElement(i, [0, 0, 0])
          pts.push([W[0] * x + W[4] * y + W[8] * z + W[12], W[1] * x + W[5] * y + W[9] * z + W[13], W[2] * x + W[6] * y + W[10] * z + W[14]].map((a) => a * 1000))
        }
      }
    }
    nd.listChildren().forEach(visita)
  }
  visita(docP.getRoot().listNodes().find((x) => x.getName() === 'teto'))
  // só o teto de fato (y >= 1150: a chapa do painel desce pelas colunas), com janela de 90 mm e mediana de três vizinhos
  const bruta = []
  for (let x = 320; x >= -1310; x -= 40) {
    const faixa = pts.filter((p) => Math.abs(p[0] - x) < 45 && p[2] < 0 && p[1] >= (x <= 160 && x >= -1000 ? 1250 : 1150))
    if (!faixa.length) continue
    const q = faixa.reduce((a, b) => (b[2] < a[2] ? b : a))
    bruta.push([x, q[1], q[2]])
  }
  const med = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)]
  const borda = bruta.map((q, i) => {
    const viz = bruta.slice(Math.max(0, i - 1), i + 2)
    return [q[0], med(viz.map((v) => v[1])), med(viz.map((v) => v[2]))].map(r1)
  })
  saida.contornos.borda_teto_e = borda
  console.log('borda do teto', borda.length, JSON.stringify(borda[0]), JSON.stringify(borda[borda.length - 1]))
}
saida.ancoras = ancoras
writeFileSync('data/acabamento_malhas.json', JSON.stringify(saida) + '\n')
console.log('gravado', JSON.stringify(saida).length, 'bytes')
