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
  // auxiliares (lote 15c): acelerador, ignição, alternador, partida (com o Bendix engrenado) e conjuntos explodidos
  const a = await vite.ssrLoadModule('/src/auxiliares.ts')
  const auxiliares = []
  const posesDe = (e) => new Map([...a.posesAuxiliares({ ...a.AUX_REPOUSO, ...e })])
  const casoAux = (nome, tipo, mapa) => auxiliares.push({ nome, tipo, poses: Object.fromEntries([...mapa].map(([id, m]) => [id, emMm(m)])) })
  casoAux('repouso', 'movimento', posesDe({}))
  for (const [acelerador, afogador] of [[0.3, 1], [0.6, 0.5], [0.8, 0], [1, 0], [1, 1]])
    casoAux(`acelerador ${acelerador}, afogador ${afogador}`, 'movimento', posesDe({ acelerador, afogador, rpm: 3000 }))
  for (const [rpm, acelerador] of [[0, 0], [825, 0], [2500, 0.35], [4500, 0.35], [4500, 1]])
    for (const virabrequim of [0, 11, 23, 37, 52, 66, 81, 97, 113, 180, 291, 405, 533, 660])
      casoAux(`ignição ${virabrequim}°, ${rpm} rpm, acelerador ${acelerador}`, 'movimento', posesDe({ virabrequim, rpm, acelerador }))
  const motor = await vite.ssrLoadModule('/src/motor.ts')
  for (const solenoide of [0.25, 0.5, 0.75, 1])
    for (const virabrequim of [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 97, 291]) {
      const pinhao = a.giroPinhao(virabrequim)
      const mapa = posesDe({ virabrequim, solenoide, pinhao, induzido: pinhao })
      const p = motor.posePeca('volante_motor', virabrequim)
      mapa.set('volante_motor', new Matrix4().makeTranslation(0, p.t[1] / 1000, p.t[2] / 1000).multiply(new Matrix4().makeRotationX(p.rotX)))
      casoAux(`partida, solenoide ${solenoide}, virabrequim ${virabrequim}°`, 'movimento', mapa)
    }
  for (const [c, { deslocamento }] of Object.entries(a.CONJUNTOS_AUX)) {
    const base = posesDe({})
    const mapa = new Map(Object.entries(deslocamento).map(([id, d]) =>
      [id, new Matrix4().makeTranslation(...d.map((v) => v / 1000)).multiply(base.get(id) ?? new Matrix4())]))
    casoAux(`${c} desmontado`, 'explodido', mapa)
  }
  // mecânica (lote 20): termostato aberto, embreagem do compressor acoplada e polias girando; e a vista explodida inteira
  const m20 = await vite.ssrLoadModule('/src/mecanica20.ts')
  const pm = await vite.ssrLoadModule('/src/poses_mecanica20.ts')
  const mecanica20 = []
  for (const [nome, termostato, acoplado, motor] of [['termostato aberto', 1, false, 0.1], ['A/C ligado: embreagem acoplada', 0.5, true, 0.37], ['A/C ligado, outra fase', 1, true, 0.81]]) {
    m20.estadoMecanica.termostato = termostato
    m20.estadoMecanica.acoplado = acoplado
    m20.fasesDeGiro.atual = { motor, compressor: motor, evaporador: 0.3 }
    mecanica20.push({ nome, poses: Object.fromEntries([...pm.posesMecanica20()].map(([id, m]) => [id, emMm(m)])) })
  }
  const { pecas } = await vite.ssrLoadModule('/src/data.ts')
  const { deslocamentoExplodir } = await vite.ssrLoadModule('/src/scene.ts')
  const explodida = Object.fromEntries(pecas.map((p) => {
    const h = (p.hospedeiro && pecas.find((x) => x.id === p.hospedeiro)) || p
    return [p.id, deslocamentoExplodir(h.geo.pos, h.sistema, 1).toArray().map((v) => v * 1000)]
  }))
  mkdirSync(dirname(saida), { recursive: true })
  writeFileSync(saida, JSON.stringify({ casos, freios, auxiliares, mecanica20, explodida, barraX: [c.BARRA_FIXA_X, c.BARRA_PONTA.x] }))
  console.log(`[poses] ${casos.length} casos em ${saida}`)
} finally {
  await vite.close()
}
