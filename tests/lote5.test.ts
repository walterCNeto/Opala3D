import { describe, expect, it } from 'vitest'
import { pecas, pecasDoItem } from '../src/data'

const peca = (id: string) => pecas.find((p) => p.id === id)!

describe('frente do motor e suspensões', () => {
  it('os itens do catálogo destacam as peças novas e refeitas', () => {
    expect(pecasDoItem('324', 5)).toEqual(['cabos_vela'])
    expect(pecasDoItem('323', 8)).toEqual(['mangueiras'])
    expect(pecasDoItem('323', 12)).toEqual(['mangueiras'])
    expect(pecasDoItem('329', 1)).toEqual(['carburador'])
    expect(pecasDoItem('325A', 4)).toEqual(['distribuidor'])
    expect(pecasDoItem('335', 11)).toEqual(['radiador'])
    expect(pecasDoItem('355', 1)).toEqual(['cilindro_mestre'])
    expect(pecasDoItem('350', 9)).toEqual(['bandeja_sup_e', 'bandeja_sup_d'])
    expect(pecasDoItem('350', 23)).toEqual(['ponta_eixo_e', 'ponta_eixo_d'])
    expect(pecasDoItem('351B', 16)).toEqual(['barra_lateral'])
  })

  it('o servo-freio, sem figura numerada, está marcado como estimado', () => {
    expect(peca('servo_freio').estimado).toBe(true)
    expect(peca('servo_freio').ref_fig).toBeUndefined()
  })

  it('o carburador assenta no coletor de admissão e sustenta o filtro de ar', () => {
    const topo = (id: string) => {
      const { pos, envelope } = peca(id).geo
      return pos[1] + envelope!.centro![1] + envelope!.dim[1] / 2
    }
    const c = peca('carburador').geo
    expect(topo('carburador')).toBeCloseTo(peca('filtro_ar').geo.pos[1] - peca('filtro_ar').geo.h! / 2, 1)
    expect(c.pos[1] + c.envelope!.centro![1] - c.envelope!.dim[1] / 2).toBeCloseTo(699.4, 1)
  })
})
