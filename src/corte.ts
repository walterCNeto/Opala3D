import { Plane, Vector3, type Box3 } from 'three'

/** Curso do slider de corte (x do mundo, em m): da traseira à frente do carro. */
export const CORTE_MIN = -2.7
export const CORTE_MAX = 2.2

/** Plano de corte para o valor do slider: mantém o que está em x <= valor e descarta o resto. */
export function planoDeCorte(valor: number): Plane {
  const x = Math.min(CORTE_MAX, Math.max(CORTE_MIN, valor))
  return new Plane(new Vector3(-1, 0, 0), x)
}

/** Distância (m) entre o plano reajustado e a caixa das peças. */
export const FOLGA_CORTE = 0.05

/**
 * Novo valor do slider para o corte não tirar nada da caixa (mundo, m): logo além dela, do lado
 * mantido. null = o corte atual já a preserva (ou o curso acabou).
 */
export function ajustarCorte(valor: number, caixa: Box3): number | null {
  const atual = planoDeCorte(valor).constant
  if (caixa.isEmpty() || caixa.max.x <= atual) return null
  // arredonda para o passo do slider (0,01), sempre para o lado de fora da caixa
  const novo = Math.min(CORTE_MAX, Math.ceil((caixa.max.x + FOLGA_CORTE) * 100 - 1e-6) / 100)
  return novo > atual ? novo : null
}
