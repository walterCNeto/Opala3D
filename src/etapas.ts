/**
 * Carregamento em etapas: primeiro o opala.glb (e a carroceria), depois, em segundo plano, o
 * opala_detalhe.glb. Até ele chegar, as peças de detalhe não entram na cena nem no quiz.
 */
import { create } from 'zustand'
import { pecas, type Peca } from './data'

export const ARQUIVO_PRINCIPAL = 'opala.glb'
export const ARQUIVO_DETALHE = 'opala_detalhe.glb'
/** A carroceria em painéis do catálogo (lote 17): carregada sob demanda, junto com o modo Lataria própria. */
export const ARQUIVO_PAINEIS = 'lataria_paineis.glb'

export const ehDetalhe = (p: Pick<Peca, 'glb'>) => !!p.glb?.startsWith(`${ARQUIVO_DETALHE}#`)

const idsDetalhe = new Set(pecas.filter(ehDetalhe).map((p) => p.id))

/** `pronto`: o detalhe chegou, ou falhou (aí as peças dele aparecem como placeholder). */
export const useDetalhes = create<{ pronto: boolean }>(() => ({ pronto: false }))

/** true se alguma das peças ainda espera o segundo arquivo. */
export const esperaDetalhe = (ids: string[], pronto: boolean) => !pronto && ids.some((id) => idsDetalhe.has(id))

/** Alvos do quiz cujas peças já podem aparecer. */
export const carregados = <T extends { ids: string[] }>(alvos: T[], pronto: boolean) =>
  alvos.filter((a) => !esperaDetalhe(a.ids, pronto))
