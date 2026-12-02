import { Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { CORTE_MAX, CORTE_MIN, planoDeCorte } from '../src/corte'

const mantem = (valor: number, x: number) => planoDeCorte(valor).distanceToPoint(new Vector3(x, 1.8, 0.5)) >= 0

describe('plano de corte', () => {
  it('curso de -2,7 m a +2,2 m', () => {
    expect([CORTE_MIN, CORTE_MAX]).toEqual([-2.7, 2.2])
  })

  it('é perpendicular a x e passa pelo valor do slider', () => {
    for (const v of [-2.7, -1.12, 0, 1.1, 2.2]) {
      const p = planoDeCorte(v)
      expect(p.normal.toArray()).toEqual([-1, 0, 0])
      expect(p.distanceToPoint(new Vector3(v, 3, -2))).toBeCloseTo(0, 10)
    }
  })

  it('mantém a parte de trás e descarta a da frente', () => {
    expect(mantem(1.1, 1.0)).toBe(true)
    expect(mantem(1.1, -2.6)).toBe(true)
    expect(mantem(1.1, 1.2)).toBe(false)
  })

  it('limita valores fora do curso', () => {
    expect(planoDeCorte(-10).constant).toBe(CORTE_MIN)
    expect(planoDeCorte(10).constant).toBe(CORTE_MAX)
  })
})
