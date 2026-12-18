/**
 * Capturas do lote 22c (Chrome headless pelo protocolo CDP, 1280x720). Sobe o `vite` e o Chrome, tira as 3 imagens e encerra
 * os dois processos que ele mesmo abriu (nunca o Chrome do usuário). Câmera: preset de src/vistas.ts (carro no chão).
 * Uso: node tools/capturar_lote22c.mjs <pasta de saída> [chrome.exe]      (só com o app em modo DEV: usa window.__estado)
 */
import { spawn, spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const saida = process.argv[2] ?? 'capturas/lote22c'
const chrome = process.argv[3] ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const PORTA_APP = 5199
const PORTA_CDP = 9333
mkdirSync(saida, { recursive: true })
const perfil = mkdtempSync(join(tmpdir(), 'opala-chrome-'))
const espera = (ms) => new Promise((r) => setTimeout(r, ms))
const filhos = []
const matar = () => {
  for (const f of filhos) if (f.pid) spawn('taskkill', ['/PID', String(f.pid), '/T', '/F'], { stdio: 'ignore' })
  // o Chrome entrega o trabalho a processos filhos soltos: só os que usam o NOSSO perfil temporário (nunca o Chrome do usuário)
  const nome = perfil.split(/[\/]/).pop()
  spawnSync('powershell', ['-NoProfile', '-Command', `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*${nome}*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }`], { stdio: 'ignore' })
}
process.on('exit', matar)

const vite = spawn('npx', ['vite', '--port', String(PORTA_APP), '--strictPort'], { shell: true, stdio: 'ignore' })
filhos.push(vite)
for (let i = 0; i < 60; i++) {
  try { if ((await fetch(`http://localhost:${PORTA_APP}/`)).ok) break } catch { /* ainda subindo */ }
  await espera(500)
}
const nav = spawn(chrome, [`--headless=new`, `--remote-debugging-port=${PORTA_CDP}`, `--user-data-dir=${perfil}`, '--window-size=1280,720', '--hide-scrollbars',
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

try {
  await cmd('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  await cmd('Page.navigate', { url: `http://localhost:${PORTA_APP}/` })
  for (let i = 0; i < 120; i++) { if (await avaliar('!!window.__estado')) break; await espera(500) }
  const e = 'window.__estado'
  // lataria própria (o interior só aparece nela), sem o painel lateral na imagem
  await avaliar(`${e}.loja.getState().setCarroceria('propria')`)
  await avaliar(`(document.head.appendChild(Object.assign(document.createElement('style'), { textContent: '.painel{display:none!important}' })), true)`)
  for (let i = 0; i < 360; i++) { if (!(await avaliar(`document.body.innerText.includes('carregando')`))) break; await espera(1000) }
  console.log('detalhes carregados')
  // lote 22c: os interruptores no console, a porta por dentro com o vidro descendo e a roda dianteira
  await avaliar(`Promise.all([import('/src/useVidros.ts')]).then(([v]) => { window.__vidros = v; return true })`)
  const tirar = async (nome, antes, camera) => {
    await avaliar(antes)
    await espera(3000)
    // câmera própria, em metros no referencial do carro (a vista de captura já o pôs no chão)
    await avaliar(`(() => { const { camera, controls, invalidate } = window.__cena(); camera.position.set(${camera[0]}); controls.target.set(${camera[1]}); camera.near = 0.02; camera.updateProjectionMatrix(); controls.minDistance = 0.05; controls.update(); invalidate(); return true })()`)
    await espera(6000)
    const img = await cmd('Page.captureScreenshot', { format: 'png' })
    writeFileSync(join(saida, nome), Buffer.from(img.result.data, 'base64'))
    console.log('capturado', nome)
  }
  await tirar('1_console_interruptores.png', `(${e}.interior.getState().set({ chave: 'ignicao' }), ${e}.interior.getState().irParaVista('captura'), true)`, [[-0.12, 1.12, 0.0], [0.24, 0.63, 0.0]])
  const porta = ['porta_diant_estrutura_e', 'porta_diant_armacao_janela_e', 'vidro_porta_diant_e', 'regulador_vidro_diant_e', 'motor_vidro_diant_e', 'chicote_porta_diant_e']
  await tirar('2_porta_por_dentro_vidro.png', `(${e}.loja.setState({ isolado: ${JSON.stringify(porta)} }), window.__vidros.useVidros.setState({ alvo: { porta_diant_e: 0.55 } }), true)`, [[0.35, 1.05, 0.55], [0.08, 0.76, -0.82]])
  await tirar('3_roda_dianteira.png', `(${e}.loja.setState({ isolado: null }), true)`, [[1.55, 0.5, -2.0], [1.33, 0.31, -0.72]])
} finally {
  try { ws.close() } catch { /* já fechado */ }
  matar()
  await espera(1500)
  try { rmSync(perfil, { recursive: true, force: true }) } catch { /* o Chrome ainda solta o perfil */ }
}
