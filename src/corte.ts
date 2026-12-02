import { Plane, Vector3 } from 'three'

/** Curso do slider de corte (x do mundo, em m): da traseira à frente do carro. */
export const CORTE_MIN = -2.7
export const CORTE_MAX = 2.2

/** Plano de corte para o valor do slider: mantém o que está em x <= valor e descarta o resto. */
export function planoDeCorte(valor: number): Plane {
  const x = Math.min(CORTE_MAX, Math.max(CORTE_MIN, valor))
  return new Plane(new Vector3(-1, 0, 0), x)
}
