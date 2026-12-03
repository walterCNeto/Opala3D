import { describe, expect, it } from 'vitest'
import { pecas, pecasDoItem } from '../src/data'

const peca = (id: string) => pecas.find((p) => p.id === id)!

/** Limites (mm, referencial do carro) da malha de uma peça sem rotação. */
function caixa(id: string) {
  const { pos, envelope } = peca(id).geo
  const { dim, centro = [0, 0, 0] } = envelope!
  return [0, 1, 2].map((i) => [pos[i] + centro[i] - dim[i] / 2, pos[i] + centro[i] + dim[i] / 2])
}

const ESTIMADAS = ['tanque', 'bateria', 'cabo_bateria', 'barra_estab_diant', 'tubo_escape_diant', 'silenciador',
  'tubo_escape_tras', 'ponteira', 'suportes_escape']

describe('fechamento do modelo', () => {
  it('peças sem figura numerada estão marcadas como estimadas e sem itens do catálogo', () => {
    for (const id of ESTIMADAS) {
      expect(peca(id).estimado, id).toBe(true)
      expect(peca(id).ref_fig, id).toBeUndefined()
      expect(peca(id).itens_ref, id).toBeUndefined()
    }
  })

  it('só o cabo terra responde pelo item 24 da Fig. 324', () => {
    expect(pecasDoItem('324', 24)).toEqual(['cabo_terra'])
    expect(peca('cabo_terra').estimado).toBeUndefined()
  })

  it('o escapamento sai do coletor e termina atrás, do lado esquerdo', () => {
    const coletor = peca('coletor_escape').geo
    const saida = coletor.pos[1] - coletor.dim![1] / 2
    expect(caixa('tubo_escape_diant')[1][1]).toBeCloseTo(saida, 0)
    const ponta = caixa('ponteira')
    expect(ponta[0][0]).toBeLessThan(-2600)
    expect(ponta[2][1]).toBeLessThan(-400)
    // nenhum trecho passa para a direita
    for (const id of ['tubo_escape_diant', 'silenciador', 'tubo_escape_tras', 'ponteira', 'suportes_escape'])
      expect(caixa(id)[2][1], id).toBeLessThan(0)
    // as emendas se sobrepõem em x
    expect(caixa('tubo_escape_diant')[0][0]).toBeLessThan(caixa('silenciador')[0][1])
    expect(caixa('tubo_escape_tras')[0][1]).toBeGreaterThan(caixa('silenciador')[0][0])
    expect(caixa('ponteira')[0][1]).toBeGreaterThan(caixa('tubo_escape_tras')[0][0])
  })

  it('o tubo traseiro passa por cima do eixo', () => {
    const eixo = peca('carcaca_eixo').geo
    expect(caixa('tubo_escape_tras')[1][1]).toBeGreaterThan(eixo.pos[1] + eixo.r! + 100)
  })

  it('o bocal do tanque sobe atrás da placa, no centro do painel traseiro', () => {
    const [x, y, z] = caixa('tanque')
    expect(x[0]).toBeLessThan(-2510)
    expect(y[1]).toBeGreaterThan(700)
    // nada sai mais pelas laterais: a caixa é simétrica em z
    expect(z[0]).toBeCloseTo(-z[1], 0)
  })
})
