import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterAll, describe, expect, it } from 'vitest'
import { avisoSemFiguras } from '../src/figuras'
import { soLocal } from '../src/modelos'
import { BASE_PUBLICA, limparDist, proibidos } from '../vite.publico'

const raiz = fileURLToPath(new URL('..', import.meta.url))
const temp = mkdtempSync(join(tmpdir(), 'opala-publico-'))
afterAll(() => rmSync(temp, { recursive: true, force: true }))

function criar(dir: string, arquivos: string[]) {
  for (const a of arquivos) {
    mkdirSync(dirname(join(dir, a)), { recursive: true })
    writeFileSync(join(dir, a), 'x')
  }
}

describe('build público', () => {
  it('a limpeza tira a carroceria, o modelo-fonte e as figuras (manual e catálogo GM) e a transcrição do catálogo, e só eles', () => {
    const dir = join(temp, 'falso')
    const ficam = ['index.html', 'models/opala.glb', 'models/opala_detalhe.glb', 'models/lataria.glb', 'models/lataria_paineis.glb', 'models/oficina.glb', 'hdri/armazem.hdr', 'draco/draco_decoder.wasm']
    criar(dir, [...ficam, 'models/carroceria.glb', 'Opala92.glb', 'models/Opala92.glb', 'figs/indice.json', 'figs/325A.jpg', 'figs_gm/indice.json', 'figs_gm/3.jpg', 'dados_gm/catalogo_gm.json', 'assets/fixadores_gm.json'])
    expect(limparDist(dir).sort()).toEqual(['Opala92.glb', 'assets/fixadores_gm.json', 'dados_gm', 'figs', 'figs_gm', 'models/Opala92.glb', 'models/carroceria.glb'])
    expect(proibidos(dir)).toEqual([])
    for (const a of ficam) expect(existsSync(join(dir, a)), a).toBe(true)
  })

  it('o build de verdade sai com a base do Pages e sem os arquivos locais', () => {
    const saida = join(temp, 'dist')
    const env: NodeJS.ProcessEnv = { ...process.env, NODE_ENV: 'production' }
    delete env.VITEST
    execFileSync(process.execPath, [join(raiz, 'node_modules/vite/bin/vite.js'), 'build', '--mode', 'publico', '--outDir', saida, '--emptyOutDir'], {
      cwd: raiz,
      env,
      stdio: 'pipe',
    })
    expect(proibidos(saida)).toEqual([])
    for (const a of ['figs_gm', 'dados_gm', 'catalogo_gm.json', 'fixadores_gm.json']) expect(existsSync(join(saida, a)), a).toBe(false)
    // nem a transcrição do catálogo da GM vai no JavaScript
    const js = readdirSync(join(saida, 'assets')).filter((a) => a.endsWith('.js'))
    expect(js.filter((a) => readFileSync(join(saida, 'assets', a), 'utf-8').includes('material da GM; uso local'))).toEqual([])
    expect(readFileSync(join(saida, 'index.html'), 'utf-8')).toContain(`${BASE_PUBLICA}assets/`)
    for (const a of ['models/opala.glb', 'models/opala_detalhe.glb', 'models/lataria.glb', 'models/lataria_paineis.glb', 'models/oficina.glb', 'hdri/armazem.hdr', 'draco/draco_decoder.wasm'])
      expect(existsSync(join(saida, a)), a).toBe(true)
  }, 180_000)

  const dist = join(raiz, 'dist')
  const distPublico = existsSync(join(dist, 'index.html')) && readFileSync(join(dist, 'index.html'), 'utf-8').includes(BASE_PUBLICA)
  // o build local pode levar tudo; só um dist com a base do Pages é conferido
  it.skipIf(!distPublico)('o dist público não contém carroceria.glb, Opala92.glb, figs, figs_gm nem o catálogo GM', () => {
    expect(proibidos(dist)).toEqual([])
  })

  it('o site não pede ao servidor o que só existe na versão local', () => {
    expect(soLocal('/Opala3D/models/carroceria.glb')).toBe(true)
    expect(soLocal('/Opala3D/figs/indice.json')).toBe(true)
    expect(soLocal('/Opala3D/figs_gm/indice.json')).toBe(true)
    expect(soLocal('/Opala3D/dados_gm/catalogo_gm.json')).toBe(true)
    expect(soLocal('/Opala3D/models/lataria.glb')).toBe(false)
    expect(soLocal('/Opala3D/models/opala.glb')).toBe(false)
  })

  it('sem as figuras, o aviso público aponta para a lista', () => {
    expect(avisoSemFiguras(true)).toBe('As vistas explodidas do manual ficam só na versão local; a lista de itens está abaixo')
    expect(avisoSemFiguras(false)).toContain('extrair_figuras.py')
  })
})
