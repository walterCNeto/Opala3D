import { describe, expect, it } from 'vitest'
import { ID_CASCA } from '../src/enquadrar'
import { pecas } from '../src/data'

const peca = (id: string) => pecas.find((p) => p.id === id)!

/** Limites (mm, referencial do carro) da malha de uma peça sem rotação. */
function caixa(id: string) {
  const { pos, envelope } = peca(id).geo
  const { dim, centro = [0, 0, 0] } = envelope!
  return [0, 1, 2].map((i) => [pos[i] + centro[i] - dim[i] / 2, pos[i] + centro[i] + dim[i] / 2])
}

describe('longarinas e assoalho traseiro', () => {
  it('são peças estimadas da estrutura; a direita é o espelho da esquerda', () => {
    for (const id of ['longarina_e', 'longarina_d', 'assoalho_tras']) {
      expect(peca(id).estimado, id).toBe(true)
      expect(peca(id).sistema, id).toBe('estrutura')
    }
    expect(caixa('longarina_e')[2][1]).toBeLessThan(0)
    expect(peca('longarina_d').geo.pos[2]).toBe(-peca('longarina_e').geo.pos[2])
    expect(ID_CASCA.has('assoalho_tras')).toBe(true)
  })

  it('vão da frente da travessa dianteira até atrás do tanque', () => {
    const [x] = caixa('longarina_e')
    const travessa = peca('travessa_diant').geo
    expect(x[1]).toBeGreaterThan(travessa.pos[0] + travessa.dim![0] / 2)
    expect(x[0]).toBeLessThan(caixa('tanque')[0][0] + 100)
    expect(x[1]).toBeGreaterThan(caixa('barra_estab_diant')[0][1] - 10)
  })

  it('os suportes da barra, do braço intermediário e do escapamento alcançam as longarinas', () => {
    const longarina = caixa('longarina_e')
    // a barra encosta por baixo do trecho dianteiro
    expect(caixa('barra_estab_diant')[1][1]).toBeGreaterThanOrEqual(297)
    // o suporte do escapamento atrás do eixo
    expect(caixa('suportes_escape')[0][0]).toBeLessThan(peca('carcaca_eixo').geo.pos[0] - 500)
    expect(caixa('suportes_escape')[2][0]).toBeGreaterThanOrEqual(longarina[2][0])
  })
})
