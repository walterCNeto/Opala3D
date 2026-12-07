import { existsSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { join, resolve } from 'node:path'
import type { Plugin } from 'vite'

export const BASE_PUBLICA = '/Opala3D/'

/** Os únicos modelos que podem sair no site: os gerados pelos scripts daqui (CC BY 4.0). */
const MODELOS_PUBLICOS = new Set(['opala.glb', 'opala_detalhe.glb', 'lataria.glb', 'lataria_paineis.glb', 'oficina.glb'])

/** Transcrição do catálogo da GM: fica em data/, fora do git, e só o build completo a leva, em dados_gm/. */
export const DADOS_GM = ['catalogo_gm.json', 'fixadores_gm.json']

/**
 * Caminhos (relativos a dir) que não podem ser publicados: as figuras do manual e do catálogo GM e qualquer modelo
 * fora da lista (carroceria.glb, Opala92.glb ou um .glb solto em public/).
 */
export function proibidos(dir: string, rel = ''): string[] {
  return readdirSync(join(dir, rel), { withFileTypes: true }).flatMap((e) => {
    const caminho = rel ? `${rel}/${e.name}` : e.name
    const nome = e.name.toLowerCase()
    if (e.isDirectory()) return ['figs', 'figs_gm', 'dados_gm'].includes(nome) ? [caminho] : proibidos(dir, caminho)
    if (DADOS_GM.includes(nome) || nome === 'configuracao_privada.json') return [caminho]
    return /\.(glb|gltf|blend)$/.test(nome) && !MODELOS_PUBLICOS.has(e.name) ? [caminho] : []
  })
}

export function limparDist(dir: string): string[] {
  const achados = proibidos(dir)
  for (const c of achados) rmSync(join(dir, c), { recursive: true, force: true })
  return achados
}

/** Serve (dev) e copia para o dist (build completo) os dados_gm/ que existirem em data/. */
export function dadosGm(): Plugin {
  let raiz = ''
  const ler = (nome: string) => {
    const caminho = join(raiz, 'data', nome)
    return existsSync(caminho) ? readFileSync(caminho) : undefined
  }
  return {
    name: 'dados-gm',
    configResolved(c) {
      raiz = c.root
    },
    configureServer(servidor) {
      servidor.middlewares.use((req, res, next) => {
        const url = req.url?.split('?')[0]
        const nome = DADOS_GM.find((n) => url === `/dados_gm/${n}`)
        const dados = nome && ler(nome)
        if (!dados) return next()
        res.setHeader('Content-Type', 'application/json; charset=utf-8')
        res.end(req.method === 'HEAD' ? undefined : dados)
      })
    },
    generateBundle() {
      for (const nome of DADOS_GM) {
        const dados = ler(nome)
        if (dados) this.emitFile({ type: 'asset', fileName: `dados_gm/${nome}`, source: dados })
        else this.warn(`data/${nome} não existe: o build sai sem ele`)
      }
    },
  }
}

/** No fim do build, tira do dist o que o Vite copiou de public/ e não pode ir para o site. */
export function semArquivosLocais(): Plugin {
  let saida = ''
  return {
    name: 'sem-arquivos-locais',
    apply: 'build',
    configResolved(c) {
      saida = resolve(c.root, c.build.outDir)
    },
    closeBundle() {
      if (!existsSync(saida)) return
      const removidos = limparDist(saida)
      if (removidos.length) console.log(`[público] fora do dist: ${removidos.join(', ')}`)
    },
  }
}
