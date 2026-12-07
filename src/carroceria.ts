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
 * Na lataria própria a carroceria é a em painéis (sistema "carroceria"): o monobloco inteiro sai e os painéis entram.
 * Na escaneada, que é de malha única, os painéis não existem.
 */
export const escondidaPorCarroceria = (p: Pick<Peca, 'id' | 'sistema'>, atual: Carroceria | undefined): boolean =>
  p.sistema === 'carroceria' || p.sistema === 'acabamento' || p.sistema === 'interior' ? atual !== 'propria' : p.id === 'monobloco' && atual === 'propria'

/**
 * A peça com o glb da carroceria escolhida; as que não têm malha própria saem como entraram.
 * Enquanto não há decisão, fica sem glb (placeholder).
 */
export function comCarroceria(p: Peca, atual: Carroceria | undefined): Peca {
  // o acabamento procedural (lotes 18 e 19) só vale na lataria própria; nas outras, as luminárias voltam ao glb
  if (p.forma && p.glb && atual !== 'propria') return { ...p, forma: undefined }
  if (!p.glb_proprio || atual === 'escaneada') return p
  return { ...p, glb: atual && p.glb_proprio }
}
