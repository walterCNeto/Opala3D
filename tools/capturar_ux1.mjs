/**
 * Capturas do lote UX1 (Chrome headless pelo CDP): Circuitos flutuando, dois painéis abertos (1280x720) e o layout de
 * celular em 390x844. Sobe o `vite` e o Chrome e encerra, pelo PID, só o que abriu. Só em modo DEV (usa window.__estado).
 * Uso: node tools/capturar_ux1.mjs <pasta de saída> [chrome.exe]
 */
import { spawn, spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const saida = process.argv[2] ?? 'capturas/ux1'
const chrome = process.argv[3] ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const PORTA_APP = 5198
const PORTA_CDP = 9334
mkdirSync(saida, { recursive: true })
const perfil = mkdtempSync(join(tmpdir(), 'opala-ux1-'))
const espera = (ms) => new Promise((r) => setTimeout(r, ms))
const filhos = []
const matar = () => {
  for (const f of filhos) if (f.pid) spawnSync('taskkill', ['/PID', String(f.pid), '/T', '/F'], { stdio: 'ignore' })
}
process.on('exit', matar)

const vite = spawn('npx', ['vite', '--port', String(PORTA_APP), '--strictPort'], { shell: true, stdio: 'ignore' })
filhos.push(vite)
for (let i = 0; i < 60; i++) {
  try { if ((await fetch(`http://localhost:${PORTA_APP}/`)).ok) break } catch { /* ainda subindo */ }
  await espera(500)
}
const nav = spawn(chrome, ['--headless=new', `--remote-debugging-port=${PORTA_CDP}`, `--user-data-dir=${perfil}`, '--window-size=1280,720', '--hide-scrollbars',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', 'about:blank'], { stdio: 'ignore' })
filhos.push(nav)
let alvo
for (let i = 0; i < 40 && !alvo; i++) {
  try { alvo = (await (await fetch(`http://127.0.0.1:${PORTA_CDP}/json`)).json()).find((t) => t.type === 'page') } catch { await espera(500) }
}
const ws = new WebSocket(alvo.webSocketDebuggerUrl)
await new Promise((r) => (ws.onopen = r))
let id = 0
const pend = new Map()
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id) } }
const cmd = (method, params = {}) => new Promise((r) => { const n = ++id; pend.set(n, r); ws.send(JSON.stringify({ id: n, method, params })) })
const avaliar = async (expressao) => (await cmd('Runtime.evaluate', { expression: expressao, awaitPromise: true, returnByValue: true })).result?.result?.value
const carregar = async (largura, altura, celular) => {
  await cmd('Emulation.setDeviceMetricsOverride', { width: largura, height: altura, deviceScaleFactor: 1, mobile: celular })
  await cmd('Page.navigate', { url: `http://localhost:${PORTA_APP}/` })
  for (let i = 0; i < 120; i++) { if (await avaliar('!!window.__estado && !!document.querySelector(".barra")')) break; await espera(500) }
  for (let i = 0; i < 360; i++) { if (!(await avaliar(`document.body.innerText.includes('carregando')`))) break; await espera(1000) }
  await espera(3000)
}
const tirar = async (nome) => {
  const img = await cmd('Page.captureScreenshot', { format: 'png' })
  writeFileSync(join(saida, nome), Buffer.from(img.result.data, 'base64'))
  console.log('capturado', nome)
}
const clicar = (rotulo) => avaliar(`(document.querySelector('.barra [aria-label="${rotulo}"]').click(), true)`)

try {
  await cmd('Page.enable')
  await carregar(1280, 720, false)
  await avaliar(`(localStorage.clear(), true)`)
  await carregar(1280, 720, false)
  // 1: Circuitos flutuando (clique no ícone da barra), circuito da partida escolhido
  await clicar('Circuitos')
  await espera(2500)
  await avaliar(`(async () => { const c = await import('/src/circuitos.ts'); window.__estado.circuitos.getState().escolher(c.circuitos[0].id); return true })()`)
  await espera(6000)
  await tirar('1_circuitos_flutuando.png')
  // 2: dois painéis (Ajustes de fábrica + Peça por busca de PN)
  await carregar(1280, 720, false)
  await avaliar(`(async () => { const d = await import('/src/data.ts'); const p = d.pecas.find((x) => x.pn_gm?.length); window.__estado.loja.getState().verNo3D([p.id]); return p.id })()`)
  await espera(8000)
  await tirar('2_dois_paineis.png')
  // 3: celular: barra embaixo e gaveta de meia tela
  await avaliar(`(localStorage.clear(), true)`)
  await carregar(390, 844, true)
  await clicar('Interior')
  await espera(2500)
  await tirar('3_celular_390x844.png')
} finally {
  try { ws.close() } catch { /* já fechado */ }
  matar()
  await espera(1500)
  try { rmSync(perfil, { recursive: true, force: true }) } catch { /* o Chrome ainda solta o perfil */ }
}
