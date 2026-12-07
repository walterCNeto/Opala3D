// Cobertura do catálogo GM (a mesma conta do painel e dos testes): node tools/cobertura.mjs
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'
const raiz = fileURLToPath(new URL('..', import.meta.url))
const vite = await createServer({ root: raiz, server: { middlewareMode: true, hmr: false, watch: null }, appType: 'custom', logLevel: 'error' })
try {
  const G = await vite.ssrLoadModule('/src/catalogoGm.ts')
  const D = await vite.ssrLoadModule('/src/data.ts')
  const L = await vite.ssrLoadModule('/src/linhas.ts')
  const catalogo = JSON.parse(readFileSync(`${raiz}data/catalogo_gm.json`, 'utf-8'))
  const c = G.cobertura(catalogo.itens, D.pecas, undefined, L.linhas)
  console.log(`pecas ${c.pecas.ligados}/${c.pecas.total} (${G.percentual(c.pecas)})`)
  console.log(`fixadores ${c.fixadores.ligados}/${c.fixadores.total} (${G.percentual(c.fixadores)})`)
  console.log(`verificar ${c.verificar}; pecas no app ${D.pecas.length}`)
} finally { await vite.close() }
