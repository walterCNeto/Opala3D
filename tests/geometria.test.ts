import { Euler, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { pecas } from '../src/data'

const peca = (id: string) => pecas.find((p) => p.id === id)!

/** Pontas (-h/2, +h/2) do eixo de um cilindro, em mm no referencial do carro. */
function extremos(id: string) {
  const { pos, rot = [0, 0, 0], h } = peca(id).geo
  const [x, y, z] = rot.map((g) => (g * Math.PI) / 180)
  const meio = new Vector3(0, h! / 2, 0).applyEuler(new Euler(x, y, z))
  return [new Vector3(...pos).sub(meio), new Vector3(...pos).add(meio)]
}

/** Ponta dianteira (olhal de raio 20) do Pitman e do braço intermediário. */
function ponta(id: string) {
  const { pos, dim } = peca(id).geo
  return new Vector3(pos[0] + dim![0] / 2 - 20, pos[1], pos[2])
}

describe('direção em paralelogramo', () => {
  it('tirante central liga o Pitman (esquerda) ao braço intermediário (direita)', () => {
    const [e, d] = extremos('barra_central')
    for (const [junta, id] of [[e, 'braco_pitman'], [d, 'braco_intermediario']] as const) {
      const braco = ponta(id)
      expect(junta.x).toBeCloseTo(braco.x, 1)
      expect(junta.z).toBeCloseTo(braco.z, 1)
    }
    expect(e.z).toBeLessThan(0)
  })

  it('Pitman e intermediário são espelhados', () => {
    const a = peca('braco_pitman').geo
    const b = peca('braco_intermediario').geo
    expect(b.pos).toEqual([a.pos[0], a.pos[1], -a.pos[2]])
    expect(b.dim).toEqual(a.dim)
  })

  it('tirantes externos partem do eixo da barra central e chegam à ponta do braço curvo', () => {
    const central = peca('barra_central').geo
    for (const lado of ['e', 'd']) {
      const [fora, dentro] = extremos(`tirante_ext_${lado}`)
      expect(dentro.x).toBeCloseTo(central.pos[0], 1)
      expect(dentro.y).toBeCloseTo(central.pos[1], 1)
      expect(Math.abs(dentro.z)).toBeLessThan(central.h! / 2)
      const { pos, dim } = peca(`braco_curvo_${lado}`).geo
      expect(fora.x).toBeCloseTo(pos[0] + dim![0] / 2 - 20, 1)
      expect(Math.abs(fora.x - pos[0])).toBeLessThanOrEqual(dim![0] / 2)
      expect(Math.abs(fora.z - pos[2])).toBeLessThanOrEqual(dim![2] / 2)
    }
  })
})

describe('coluna de direção', () => {
  it('vai do volante até dentro da face traseira da caixa de direção, alinhada com o volante', () => {
    const [caixaPonta, volantePonta] = extremos('coluna_direcao')
    const volante = peca('volante').geo
    expect(volantePonta.distanceTo(new Vector3(...volante.pos))).toBeLessThan(1)
    expect(volante.pos).toEqual([350, 940, -400])
    expect(volante.rot).toEqual(peca('coluna_direcao').geo.rot)
    const { pos, envelope } = peca('caixa_direcao').geo
    const { dim, centro = [0, 0, 0] } = envelope!
    const traseira = pos[0] + centro[0] - dim[0] / 2
    expect(caixaPonta.x).toBeGreaterThan(traseira)
    expect(caixaPonta.x).toBeLessThan(traseira + 40)
    for (const i of [1, 2])
      expect(Math.abs(caixaPonta.getComponent(i) - pos[i] - centro[i])).toBeLessThanOrEqual(dim[i] / 2 - 25)
  })

  it('passa por dentro da bucha traseira da bandeja superior, sem encostar', () => {
    // bucha de dentro, de trás: eixo em x, a 83 mm do centro da bandeja e junto da borda de dentro
    const { pos, dim } = peca('bandeja_sup_e').geo
    const raio = dim![1] * 0.45 * 1.12
    const eixo = { y: pos[1], z: pos[2] + dim![2] / 2 - raio }
    const [a, b] = extremos('coluna_direcao')
    for (const x of [pos[0] - 113, pos[0] - 53]) {
      const p = a.clone().lerp(b, (x - a.x) / (b.x - a.x))
      expect(Math.hypot(p.y - eixo.y, p.z - eixo.z)).toBeGreaterThan(raio + peca('coluna_direcao').geo.r!)
    }
  })
})

describe('lados do motor (figs. 323 e 324)', () => {
  it('alternador à esquerda; partida, distribuidor, bombas, filtro e bobina à direita', () => {
    expect(peca('alternador').geo.pos[2]).toBeLessThan(0)
    for (const id of ['motor_partida', 'distribuidor', 'bomba_combustivel', 'filtro_oleo', 'bobina'])
      expect(peca(id).geo.pos[2], id).toBeGreaterThan(0)
  })
})

describe('polias e correia', () => {
  it('a correia passa pelo plano comum das três polias, dentro do raio de cada uma', () => {
    const correia = peca('correia').geo
    const [x] = correia.pos
    const polia = peca('polia_virabrequim').geo
    expect(Math.abs(polia.pos[0] - x)).toBeLessThan(polia.h! / 2)
    // a caixa da correia vai do alternador (esquerda) ao virabrequim (embaixo) e à bomba (em cima)
    const meia = correia.dim!.map((v) => v / 2)
    const dentro = (y: number, z: number) =>
      Math.abs(y - correia.pos[1]) <= meia[1] && Math.abs(z - correia.pos[2]) <= meia[2]
    for (const id of ['polia_virabrequim', 'bomba_agua', 'alternador']) {
      const { pos } = peca(id).geo
      expect(dentro(pos[1], pos[2]), id).toBe(true)
    }
    expect(correia.dim![0]).toBeLessThan(12)
  })

  it('o compensador fica na ponta dianteira do virabrequim, no mesmo eixo', () => {
    const [a, b] = extremos('virabrequim')
    const frente = Math.max(a.x, b.x)
    const { pos, h } = peca('polia_virabrequim').geo
    expect([pos[1], pos[2]]).toEqual([peca('virabrequim').geo.pos[1], 0])
    expect(pos[0] - h! / 2).toBeLessThan(frente)
    expect(pos[0] + h! / 2).toBeGreaterThan(frente)
  })
})
