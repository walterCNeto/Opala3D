import { Plane, Vector3, type Box3 } from 'three'

/** x: corte transversal, mantém a traseira. z: longitudinal, mantém o lado direito do carro. */
export type EixoCorte = 'x' | 'z'

/** Curso do slider de corte (x do mundo, em m): da traseira à frente do carro. */
export const CORTE_MIN = -2.7
export const CORTE_MAX = 2.2

/** Curso do slider por eixo (coordenada do mundo, em m). */
export const CURSO_CORTE: Record<EixoCorte, [number, number]> = { x: [CORTE_MIN, CORTE_MAX], z: [-0.9, 0.9] }

// lado mantido: -1 abaixo do valor, +1 acima
const SENTIDO: Record<EixoCorte, number> = { x: -1, z: 1 }
const limitar = (v: number, eixo: EixoCorte) => Math.min(CURSO_CORTE[eixo][1], Math.max(CURSO_CORTE[eixo][0], v))

/** Plano de corte para o valor do slider; descarta o que está além dele (x) ou aquém (z). */
export function planoDeCorte(valor: number, eixo: EixoCorte = 'x'): Plane {
  const s = SENTIDO[eixo]
  const normal = eixo === 'x' ? new Vector3(s, 0, 0) : new Vector3(0, 0, s)
  return new Plane(normal, -s * limitar(valor, eixo))
}

/** Distância (m) entre o plano reajustado e a caixa das peças. */
export const FOLGA_CORTE = 0.05

/**
 * Novo valor do slider para o corte não tirar nada da caixa (mundo, m): logo além dela, do lado
 * mantido. null = o corte atual já a preserva (ou o curso acabou).
 */
export function ajustarCorte(valor: number, caixa: Box3, eixo: EixoCorte = 'x'): number | null {
  const s = SENTIDO[eixo]
  const atual = limitar(valor, eixo)
  // coordenada espelhada em que o lado mantido é sempre "abaixo"
  const extremo = s < 0 ? caixa.max[eixo] : -caixa.min[eixo]
  const q = -s * atual
  if (caixa.isEmpty() || extremo <= q) return null
  // arredonda para o passo do slider (0,01), sempre para o lado de fora da caixa
  const novo = limitar(-s * (Math.ceil((extremo + FOLGA_CORTE) * 100 - 1e-6) / 100), eixo)
  return -s * novo > q ? novo : null
}
