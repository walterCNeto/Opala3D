import type { ItemFigura } from './data'
import { existeModelo } from './modelos'

/** public/figs/indice.json, gerado por tools/extrair_figuras.py (fica fora do git). */
export type IndiceFiguras = Record<string, { arquivo: string; pdf_pag: number; titulo: string }>

export const avisoSemFiguras = (publico: boolean) =>
  publico
    ? 'As vistas explodidas do manual ficam só na versão local; a lista de itens está abaixo'
    : 'Figuras não geradas — rode python tools/extrair_figuras.py'
export const AVISO_SEM_FIGURAS = avisoSemFiguras(__PUBLICO__)

/** URL da imagem de uma ref_fig (`arquivo` é relativo a public/); undefined se não está no índice. */
export function urlFigura(refFig: string, indice: IndiceFiguras, base = import.meta.env.BASE_URL): string | undefined {
  return Object.hasOwn(indice, refFig) ? base + indice[refFig].arquivo : undefined
}

let consulta: Promise<IndiceFiguras | null> | undefined

/** null = figuras não geradas. HEAD antes do GET, como nos modelos opcionais. */
export function carregarIndice(): Promise<IndiceFiguras | null> {
  const url = `${import.meta.env.BASE_URL}figs/indice.json`
  consulta ??= existeModelo(url)
    .then((existe) => (existe ? fetch(url).then((r) => r.json() as Promise<IndiceFiguras>) : null))
    .catch(() => null)
  return consulta
}

const normalizar = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/** Filtra pelo nome, sem diferenciar maiúsculas nem acentos. */
export function filtrarItens(itens: ItemFigura[], busca: string): ItemFigura[] {
  const q = normalizar(busca.trim())
  return q ? itens.filter((i) => normalizar(i.nome).includes(q)) : itens
}

export type Vista = { escala: number; x: number; y: number }
export const VISTA_INICIAL: Vista = { escala: 1, x: 0, y: 0 }
export const ESCALA_MAX = 8

/** Zoom mantendo parado o ponto sob o cursor (px, py relativos ao centro da área). */
export function aplicarZoom(v: Vista, fator: number, px: number, py: number): Vista {
  const escala = Math.min(ESCALA_MAX, Math.max(1, v.escala * fator))
  // voltar ao tamanho ajustado recentraliza a figura
  if (escala === 1) return VISTA_INICIAL
  const k = escala / v.escala
  return { escala, x: px - (px - v.x) * k, y: py - (py - v.y) * k }
}
