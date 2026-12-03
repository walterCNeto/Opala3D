import type { Peca } from './data'

/** "escaneada": carroceria.glb, só na versão local. "propria": lataria.glb, gerada por script. */
export type Carroceria = 'escaneada' | 'propria'

/**
 * A carroceria a mostrar. Sem escolha, a escaneada quando o arquivo existe; undefined enquanto não
 * se sabe se existe.
 */
export function carroceriaAtual(escolha: Carroceria | null, temEscaneada: boolean | undefined): Carroceria | undefined {
  if (temEscaneada === undefined) return escolha === 'propria' ? 'propria' : undefined
  if (!temEscaneada) return 'propria'
  return escolha ?? 'escaneada'
}

/**
 * A peça com o glb da carroceria escolhida; as que não têm malha própria saem como entraram.
 * Enquanto não há decisão, fica sem glb (placeholder).
 */
export function comCarroceria(p: Peca, atual: Carroceria | undefined): Peca {
  if (!p.glb_proprio || atual === 'escaneada') return p
  return { ...p, glb: atual && p.glb_proprio }
}
