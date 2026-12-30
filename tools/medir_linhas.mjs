// Relatório de folga das linhas por malha e por raio (o mesmo critério de tests/linhas_cruzamento.test.ts).
// Uso: node tools/medir_linhas.mjs [--resumo]
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'

const raiz = fileURLToPath(new URL('..', import.meta.url))
const vite = await createServer({ root: raiz, server: { middlewareMode: true, hmr: false, watch: null }, appType: 'custom', logLevel: 'error' })
try {
  const F = await vite.ssrLoadModule('/tools/folga_linhas.ts')
  let t0 = Date.now()
  const malhas = await F.malhasDoCarro()
  console.log('malhas', malhas.length, 'triângulos', malhas.reduce((n, m) => n + m.t.length / 9, 0), Date.now() - t0, 'ms')
  t0 = Date.now()
  const am = F.linhas.map((l) => F.amostrar(l))
  const obst = F.obstaculos(malhas, [])
  const varridos = F.obstaculos(malhas)
  const casos = F.casosExtremos()
  const pecas = am.flatMap((a) => F.toquesEmPecas(a, a.linha.segue ? obst : varridos))
  const emPose = new Map()
  for (const c of casos) {
    const lista = F.naPose(F.obstaculos(malhas, [c]))
    for (const l of F.linhas.filter((l) => l.segue)) {
      for (const t of F.toquesEmPecas(F.amostrar(l, c.poses), lista)) if (!emPose.has(t.linha + t.outra)) emPose.set(t.linha + t.outra, `${c.nome}: ${t.linha} x ${t.outra} ${t.folgaMm.toFixed(1)} @${t.ponto}`)
    }
  }
  console.log('em pose', emPose.size)
  console.log([...emPose.values()].join('\n'))
  console.log('linha x peça', pecas.length, Date.now() - t0, 'ms')
  t0 = Date.now()
  const pares = F.toquesEntreLinhas(am)
  console.log('linha x linha', pares.length, Date.now() - t0, 'ms')
  if (!process.argv.includes('--resumo')) {
    for (const a of am) {
      const meus = pecas.filter((t) => t.linha === a.linha.id)
      if (meus.length) console.log(a.linha.id, `L=${Math.round(a.comprimento)}`, meus.map((t) => `${t.outra}:${t.folgaMm.toFixed(0)}x${t.amostras}@${t.s}[${t.ponto}]`).join(' '))
    }
    for (const t of pares) console.log('PAR', t.linha, t.outra, t.folgaMm.toFixed(1), t.ponto.join(','), 'x' + t.amostras)
  }
} finally {
  await vite.close()
}
