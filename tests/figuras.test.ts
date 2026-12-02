import { describe, expect, it } from 'vitest'
import { rawCatalogo, rawParts, type ItemFigura } from '../src/data'
import { ESCALA_MAX, VISTA_INICIAL, aplicarZoom, filtrarItens, urlFigura } from '../src/figuras'

const indice = { '325A': { arquivo: 'figs/325A.jpg', pdf_pag: 3, titulo: 'Bloco' } }

describe('figuras do manual', () => {
  it('toda ref_fig do parts.json tem entrada no catálogo', () => {
    const catalogo = new Set(rawCatalogo.figuras.map((f) => f.fig))
    const faltando = rawParts.sistemas
      .flatMap((s) => s.pecas)
      .filter((p) => p.ref_fig && !catalogo.has(p.ref_fig))
      .map((p) => `${p.id} → ${p.ref_fig}`)
    expect(faltando).toEqual([])
  })

  it('monta a URL a partir da ref_fig, respeitando a base', () => {
    expect(urlFigura('325A', indice, '/')).toBe('/figs/325A.jpg')
    expect(urlFigura('325A', indice, '/opala/')).toBe('/opala/figs/325A.jpg')
  })

  it('sem URL para figura fora do índice', () => {
    expect(urlFigura('999', indice, '/')).toBeUndefined()
    expect(urlFigura('toString', indice, '/')).toBeUndefined()
  })

  it('busca por nome ignora acento e caixa', () => {
    const itens: ItemFigura[] = [
      { item: 1, nome: 'Cabeçote', id: 'a', classe: 'peca' },
      { item: 2, nome: 'Junta', id: 'b', classe: 'fixador_vedacao' },
    ]
    expect(filtrarItens(itens, ' CABECOTE ').map((i) => i.id)).toEqual(['a'])
    expect(filtrarItens(itens, '')).toEqual(itens)
    expect(filtrarItens(itens, 'zzz')).toEqual([])
  })

  it('zoom mantém o ponto sob o cursor e respeita os limites', () => {
    const v = aplicarZoom(VISTA_INICIAL, 2, 100, -50)
    expect(v).toEqual({ escala: 2, x: -100, y: 50 })
    expect(aplicarZoom(v, 100, 0, 0).escala).toBe(ESCALA_MAX)
    expect(aplicarZoom(v, 0.1, 30, 30)).toEqual(VISTA_INICIAL)
  })
})
