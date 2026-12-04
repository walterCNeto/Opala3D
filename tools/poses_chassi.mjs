// Escreve as poses do chassi (as mesmas funções do app) nos extremos de volante e curso, para o
// verificar_interferencias.py varrer as colisões em movimento. Uso: node tools/poses_chassi.mjs <saida.json>
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'

const saida = process.argv[2]
const vite = await createServer({
  root: fileURLToPath(new URL('..', import.meta.url)),
  server: { middlewareMode: true, hmr: false, watch: null },
  appType: 'custom',
  logLevel: 'error',
})
try {
  const c = await vite.ssrLoadModule('/src/chassi.ts')
  const volantes = [-1, -0.5, 0, 0.5, 1].map((f) => f * c.VOLANTE_MAX)
  const cursos = ([min, max]) => [min, min / 2, 0, max / 2, max]
  const casos = []
  const caso = (volante, k) => {
    const todos = { ...c.SEM_CURSO, ...k }
    const poses = Object.fromEntries([...c.posesChassi(volante, todos)].map(([id, m]) => [id, m.elements]))
    // subida das pontas da barra estabilizadora (mm): o peso ao longo dela o verificador repete
    const { x, z } = c.BARRA_PONTA
    const barra = [-z, z].map((lado) => c.subidaDaBarra(x, lado, todos))
    casos.push({ volante, cursos: todos, poses, barra })
  }
  // dianteira e traseira não se alcançam: cada metade é varrida sozinha
  const diant = cursos(c.CURSO_DIANT)
  const tras = cursos(c.CURSO_TRAS)
  for (const v of volantes) for (const de of diant) for (const dd of diant) if (v || de || dd) caso(v, { de, dd })
  for (const te of tras) for (const td of tras) if (te || td) caso(0, { te, td })
  // freios: pedal a fundo (com e sem falha) e os conjuntos de roda em vista explodida, como o app os desenha
  const f = await vite.ssrLoadModule('/src/freios.ts')
  const { Matrix4 } = await vite.ssrLoadModule('three')
  const emMm = (m) => m.elements.map((v, i) => (i >= 12 && i <= 14 ? v * 1000 : v))
  const freios = []
  for (const falha of [null, 'dianteiro', 'traseiro'])
    freios.push({ nome: `pedal a fundo, ${falha ? `falha no ${falha}` : 'sem falha'}`, tipo: 'pedal',
      poses: Object.fromEntries([...f.posesFreios(f.estadoDosFreios(1, falha))].map(([id, m]) => [id, emMm(m)])) })
  for (const c of ['freio_diant', 'freio_tras'])
    freios.push({ nome: `${c} desmontado`, tipo: 'explodido', poses: Object.fromEntries(Object.entries(f.CONJUNTOS_FREIO[c].deslocamento)
      .map(([id, d]) => [id, new Matrix4().makeTranslation(...d).elements])) })
  mkdirSync(dirname(saida), { recursive: true })
  writeFileSync(saida, JSON.stringify({ casos, freios, barraX: [c.BARRA_FIXA_X, c.BARRA_PONTA.x] }))
  console.log(`[poses] ${casos.length} casos em ${saida}`)
} finally {
  await vite.close()
}
