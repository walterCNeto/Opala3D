// Lote 17 (correção do 16c): procura o traçado do flexível dianteiro que não chega a menos de ALVO mm da travessa
// (nem de nada) em nenhuma pose extrema de volante e de curso. Imprime os pontos de passagem do lado E.
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'
const raiz = fileURLToPath(new URL('..', import.meta.url))
const vite = await createServer({ root: raiz, server: { middlewareMode: true, hmr: false, watch: null }, appType: 'custom', logLevel: 'error' })
try {
  const L = await vite.ssrLoadModule('/src/linhas.ts')
  const C = await vite.ssrLoadModule('/src/chassi.ts')
  const obst = [...L.obstaculosDoCarro(), ...L.obstaculosDosComponentes()]
  const poses = []
  for (const v of [-C.VOLANTE_MAX, 0, C.VOLANTE_MAX]) for (const de of C.CURSO_DIANT) for (const dd of C.CURSO_DIANT) poses.push(C.posesChassi(v, { ...C.SEM_CURSO, de, dd }))
  const l0 = L.linhaPorId.get('freio_flex_dia_e')
  const ALVO = Number(process.argv[2] ?? 4.5)
  const aval = (pts) => {
    const l = { ...l0, pontos: pts }
    let m = Infinity
    for (const p of poses) m = Math.min(m, L.folgaDaLinha(l, obst, p).minimaMm)
    m = Math.min(m, L.folgaDaLinha(l, obst).minimaMm)
    let esticada = 1
    for (const p of poses) { const r = L.analisar(L.curvaDe(l, p.get(l.segue))).comprimento / L.analisar(L.curvaDe(l)).comprimento; esticada = Math.max(esticada, r, 0.9 / r) }
    const raio = L.analisar(L.curvaDe(l)).raioMin
    return { m, r: raio, e: esticada, ok: m >= ALVO && raio >= l0.raio_min_mm * 0.93 && esticada < 1.45 }
  }
  console.log('atual', JSON.stringify(aval(l0.pontos)), JSON.stringify(l0.pontos))
  const ins = Number(process.argv[3] ?? 0)
  let melhor = l0.pontos.map((p) => [...p]); if (ins) melhor.splice(2, 0, melhor[1].map((v, k) => (v + melhor[2][k]) / 2)); melhor[melhor.length - 1] = [1223, 436, -604]; melhor[melhor.length - 2] = [1212, 468, -552]; let mm = aval(melhor)
  let seed = 7; const rnd = () => ((seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296 - 0.5)
  for (let it = 0; it < 5000; it++) {
    const c = melhor.map((p) => [...p])
    for (let i = 1; i < c.length - 1; i++) if (rnd() > -0.2) { c[i][0] += rnd() * 30; c[i][1] += rnd() * 30; c[i][2] += rnd() * 30 }
    const a = aval(c)
    const melhorou = (a.ok && !mm.ok) || (a.ok === mm.ok && (a.ok ? a.r + 0 * a.m > mm.r && a.m >= mm.m - 0.5 : a.m > mm.m))
    if (melhorou) { melhor = c; mm = a }
  }
  console.log('melhor', JSON.stringify(mm), JSON.stringify(melhor.map((p) => p.map((v) => Math.round(v)))))
} finally { await vite.close() }
