import { Box3, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { CORTE_MAX, CORTE_MIN, ajustarCorte, planoDeCorte } from '../src/corte'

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

describe('corte ajustado para mostrar a peça', () => {
  const caixa = (x0: number, x1: number) => new Box3(new Vector3(x0, 1.8, -0.5), new Vector3(x1, 2.2, 0.5))

  it('não mexe quando a caixa está inteira do lado mantido', () => {
    expect(ajustarCorte(1, caixa(0.2, 0.8))).toBeNull()
    expect(ajustarCorte(0.8, caixa(0.2, 0.8))).toBeNull()
  })

  it('peça atravessada ou toda removida: vai para logo além da frente da caixa', () => {
    expect(ajustarCorte(0.5, caixa(0.2, 0.8))).toBe(0.85)
    expect(ajustarCorte(-2, caixa(1.4, 1.6234))).toBe(1.68)
  })

  it('o valor devolvido preserva a caixa e não pede novo ajuste', () => {
    for (const x1 of [-1.234, 0, 0.8, 1.1, 1.5735]) {
      const v = ajustarCorte(CORTE_MIN, caixa(x1 - 0.3, x1))!
      expect(mantem(v, x1)).toBe(true)
      expect(ajustarCorte(v, caixa(x1 - 0.3, x1))).toBeNull()
    }
  })

  it('para no fim do curso', () => {
    expect(ajustarCorte(0, caixa(1.9, 2.19))).toBe(CORTE_MAX)
    expect(ajustarCorte(CORTE_MAX, caixa(2.1, 2.4))).toBeNull()
  })

  it('ignora caixa vazia', () => {
    expect(ajustarCorte(0, new Box3())).toBeNull()
  })
})

describe('corte longitudinal', () => {
  it('em z mantém o lado direito do carro', () => {
    const p = planoDeCorte(0, 'z')
    expect(p.distanceToPoint(new Vector3(1, 2, 0.3))).toBeGreaterThan(0)
    expect(p.distanceToPoint(new Vector3(1, 2, -0.3))).toBeLessThan(0)
  })

  it('o ajuste leva o plano para antes da caixa', () => {
    const caixa = new Box3(new Vector3(0, 0, -0.2), new Vector3(1, 1, 0.1))
    expect(ajustarCorte(0, caixa, 'z')).toBeCloseTo(-0.25)
    expect(ajustarCorte(-0.4, caixa, 'z')).toBeNull()
  })
})
