// Lote 16c: afasta dos obstáculos os troncos do chicote (que saem das polilinhas do lote 14, desenhadas sem o teste de
// folga). Cada ponto de passagem que deixa uma amostra a menos de ALVO mm de uma peça é empurrado para longe dela
// (pela direção em que a distância cresce); as pontas ficam. O resultado vai para data/linhas_ajustes.json, que
// tools/lote16c.py aplica por cima dos pontos originais.
// Uso: node tools/lote16c_ajustar.mjs [id ...]      (sem ids: todos os troncos do chicote)
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'

const raiz = fileURLToPath(new URL('..', import.meta.url))
const vite = await createServer({ root: raiz, server: { middlewareMode: true, hmr: false, watch: null }, appType: 'custom', logLevel: 'error' })
try {
  const L = await vite.ssrLoadModule('/src/linhas.ts')
  const { Vector3 } = await vite.ssrLoadModule('three')
  const obst = [...L.obstaculosDoCarro(), ...L.obstaculosDosComponentes()]
  const porId = new Map(obst.map((o) => [o.id, o]))
  const ALVO = L.FOLGA_MM + 5
  const pedidos = process.argv.slice(2)
  const lista = L.linhas.filter((l) => (pedidos.length ? pedidos.includes(l.id) : l.sistema === 'chicote'))
  let saida = {}
  try { saida = JSON.parse(readFileSync(`${raiz}data/linhas_ajustes.json`, 'utf-8')).linhas } catch {}

  const densificar = (pts, passo) => {
    const out = [pts[0]]
    for (let i = 1; i < pts.length; i++) {
      const a = new Vector3(...pts[i - 1]), b = new Vector3(...pts[i])
      const n = Math.max(1, Math.ceil(a.distanceTo(b) / passo))
      for (let k = 1; k <= n; k++) out.push(a.clone().lerp(b, k / n).toArray())
    }
    return out
  }
  const grad = (o, p) => {
    const g = new Vector3()
    for (const [i, e] of [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)].entries())
      g.setComponent(i, (L.distanciaAo(o, p.clone().add(e)) - L.distanciaAo(o, p.clone().sub(e))) / 2)
    if (g.lengthSq() < 1e-9) g.copy(p).sub(o.centro ?? new Vector3())
    return g.normalize()
  }
  for (const l0 of lista) {
    let pts = densificar(l0.pontos, 140)
    let ok = false
    for (let it = 0; it < 400 && !ok; it++) {
      const l = { ...l0, pontos: pts }
      const ruins = [...L.amostrasDeFolga(l, obst)].filter((a) => a.folgaMm < ALVO)
      const raioMin = L.analisar(L.curvaDe(l)).raioMin
      if (!ruins.length && raioMin >= l0.raio_min_mm * 0.93) { ok = true; break }
      const empurr = pts.map(() => new Vector3())
      const n = pts.map(() => 0)
      for (const a of ruins) {
        const o = porId.get(a.peca)
        const d = grad(o, a.ponto).multiplyScalar(ALVO - a.folgaMm + 1)
        // os dois pontos de passagem mais próximos dividem o empurrão
        const ordem = pts.map((q, i) => [i, new Vector3(...q).distanceTo(a.ponto)]).filter(([i]) => i > 0 && i < pts.length - 1).sort((x, y) => x[1] - y[1]).slice(0, 2)
        for (const [i] of ordem) { empurr[i].add(d); n[i]++ }
      }
      // o que não foi empurrado suaviza (tira os cantos vivos que o empurrão deixa); o empurrado só anda
      pts = pts.map((q, i) => {
        if (n[i]) return new Vector3(...q).addScaledVector(empurr[i], 0.8 / n[i]).toArray()
        if (i === 0 || i === pts.length - 1) return q
        const m = new Vector3(...pts[i - 1]).add(new Vector3(...pts[i + 1])).multiplyScalar(0.5)
        return new Vector3(...q).lerp(m, 0.08).toArray()
      })
    }
    const l = { ...l0, pontos: pts }
    const f = L.folgaDaLinha(l, obst)
    console.log(l0.id.padEnd(12), ok ? 'ok ' : 'não convergiu', 'folga', f.minimaMm.toFixed(1), 'R', L.analisar(L.curvaDe(l)).raioMin.toFixed(0), f.violacoes.map((v) => v.peca + ':' + v.folgaMm.toFixed(0)).join(' '))
    saida[l0.id] = pts.map((q) => q.map((v) => Math.round(v * 10) / 10))
  }
  writeFileSync(`${raiz}data/linhas_ajustes.json`, JSON.stringify({ gerado_por: 'tools/lote16c_ajustar.mjs', linhas: saida }) + '\n')
} finally {
  await vite.close()
}
