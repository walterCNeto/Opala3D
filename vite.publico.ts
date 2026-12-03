import { existsSync, readdirSync, rmSync } from 'node:fs'
import { join, resolve } from 'node:path'
import type { Plugin } from 'vite'

export const BASE_PUBLICA = '/Opala3D/'

/** Os únicos modelos que podem sair no site: os gerados pelos scripts daqui (CC BY 4.0). */
const MODELOS_PUBLICOS = new Set(['opala.glb', 'opala_detalhe.glb', 'lataria.glb', 'oficina.glb'])

/**
 * Caminhos (relativos a dir) que não podem ser publicados: as figuras do manual e qualquer modelo
 * fora da lista (carroceria.glb, Opala92.glb ou um .glb solto em public/).
 */
export function proibidos(dir: string, rel = ''): string[] {
  return readdirSync(join(dir, rel), { withFileTypes: true }).flatMap((e) => {
    const caminho = rel ? `${rel}/${e.name}` : e.name
    const nome = e.name.toLowerCase()
    if (e.isDirectory()) return nome === 'figs' ? [caminho] : proibidos(dir, caminho)
    return /\.(glb|gltf|blend)$/.test(nome) && !MODELOS_PUBLICOS.has(e.name) ? [caminho] : []
  })
}

export function limparDist(dir: string): string[] {
  const achados = proibidos(dir)
  for (const c of achados) rmSync(join(dir, c), { recursive: true, force: true })
  return achados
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
