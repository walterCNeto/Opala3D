/**
 * Capturas do lote 21 (e dos anteriores) (Chrome headless pelo protocolo CDP, 1280x720). Sobe o `vite` e o Chrome, tira as 3 imagens e encerra
 * os dois processos que ele mesmo abriu (nunca o Chrome do usuário). Câmera: preset de src/vistas.ts (carro no chão).
 * Uso: node tools/capturar.mjs <pasta de saída> [chrome.exe]      (só com o app em modo DEV: usa window.__estado)
 */
import { spawn, spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const saida = process.argv[2] ?? 'capturas/lote21'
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
  // lote 21: chave na ignição com motor girando, A/C ligado, limpador na velocidade 2 (modo Circuitos só no estado, sem isolar peças),
  // fusível 6 queimado e a tampa da caixa de fusíveis aberta
  await avaliar(`(${e}.motor.setState({ girando: true, rpm: 200 }), ${e}.linhas.getState().setCompressor(true), ${e}.linhas.getState().setLigado(true), ` +
    `${e}.circuitos.setState({ aberto: true, estado: { ignicao: 'ignicao', motor: true, luzes: 'farois', alta: false, seta: 'desligada', freio: false, re: false, buzina: false, limpador: true, limpadorVel: 2, lavador: false, acendedor: false, porta: false, capo: false, portaMalas: false, queimados: [6] } }), ` +
    `${e}.interior.getState().set({ caixaFusiveisAberta: true }), true)`)
  const tirar = async (nome, antes) => {
    await avaliar(antes)
    await espera(5000)
    const img = await cmd('Page.captureScreenshot', { format: 'png' })
    writeFileSync(join(saida, nome), Buffer.from(img.result.data, 'base64'))
    console.log('capturado', nome)
  }
  await tirar('1_caixa_de_fusiveis_aberta.png', `${e}.interior.getState().irParaVista('fusiveis')`)
  await tirar('2_cofre_com_bateria_e_ar_condicionado.png', `(${e}.loja.getState().abrirTudo(false), ${e}.loja.getState().alternarAbertura('capo'), ${e}.interior.getState().irParaVista('cofre_ac'), true)`)
  await tirar('3_para_brisa_com_limpador.png', `${e}.interior.getState().irParaVista('limpador')`)
} finally {
  try { ws.close() } catch { /* já fechado */ }
  matar()
  await espera(1500)
  try { rmSync(perfil, { recursive: true, force: true }) } catch { /* o Chrome ainda solta o perfil */ }
}
