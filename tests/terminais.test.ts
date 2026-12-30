// Abraçadeiras e porcas de conexão nas pontas das linhas (data/linhas.json, src/terminais.ts).
import { describe, expect, it } from 'vitest'
import { bocalNoMundo, linhas, terminaisDe, type Linha } from '../src/linhas'
import { geometriaDoTerminal } from '../src/terminais'

const pontas = (l: Linha) =>
  (['origem', 'destino'] as const).filter((p) => l[p].bocal).map((p) => ({ ponta: p, bocal: bocalNoMundo(l[p].peca, l[p].bocal!) }))

describe('abraçadeiras e porcas nas pontas', () => {
  it('toda ponta de mangueira em espiga tem abraçadeira, no diâmetro do bocal (ou da mangueira, se for maior)', () => {
    let n = 0
    for (const l of linhas.filter((l) => l.tipo === 'mangueira'))
      for (const { ponta, bocal } of pontas(l)) {
        if (bocal.bocal.tipo !== 'espiga') continue
        const t = l.terminais?.find((t) => t.ponta === ponta)
        expect(t?.tipo, `${l.id}.${ponta}`).toBe('abracadeira')
        expect(t!.d, `${l.id}.${ponta}`).toBeCloseTo(Math.max(bocal.bocal.d, l.diametro_mm), 2)
        n++
      }
    expect(n).toBeGreaterThanOrEqual(30)
  })

  it('todo tubo rígido tem porca de conexão em cada ponta, e a mangueira de ponta roscada também', () => {
    for (const l of linhas)
      for (const { ponta, bocal } of pontas(l))
        if (l.tipo === 'tubo_rigido' || bocal.bocal.tipo === 'rosca') expect(l.terminais?.find((t) => t.ponta === ponta)?.tipo, `${l.id}.${ponta}`).toBe('porca_conexao')
  })

  it('ficam na própria ponta, alinhadas com o bocal', () => {
    for (const l of linhas)
      for (const t of terminaisDe(l)) {
        const b = bocalNoMundo(l[t.terminal.ponta].peca, l[t.terminal.ponta].bocal!)
        expect(t.ponto.distanceTo(b.pos), l.id).toBeLessThanOrEqual(t.terminal.d + 4)
        expect(Math.abs(t.tangente.dot(b.dir)), l.id).toBeGreaterThan(0.97)
      }
  })

  it('cabos, fios e respiros sem bocal não levam nada', () => {
    for (const l of linhas.filter((l) => !l.origem.bocal && !l.destino.bocal)) expect(l.terminais ?? [], l.id).toEqual([])
  })

  it('a geometria é uma por tipo e diâmetro, em metros, e abraça o diâmetro', () => {
    for (const t of linhas.flatMap((l) => l.terminais ?? [])) {
      const g = geometriaDoTerminal(t.tipo, t.d)
      expect(geometriaDoTerminal(t.tipo, t.d)).toBe(g)
      g.computeBoundingBox()
      const largo = (g.boundingBox!.max.x - g.boundingBox!.min.x) * 1000
      expect(largo).toBeGreaterThan(t.d)
      expect(largo).toBeLessThan(1.6 * t.d + 14)
    }
  })
})
