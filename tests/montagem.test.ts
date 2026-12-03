import { beforeEach, describe, expect, it } from 'vitest'
import { giroArrastado } from '../src/volante'
import {
  BORDA_Z,
  RAIO_ENCAIXE,
  caixaDe,
  dicaDe,
  encaixa,
  espalhar,
  faltamAntes,
  montagemPorId,
  montagens,
  pecaPorId,
  pecasDe,
  proximas,
} from '../src/montagem'
import { useStore } from '../src/store'
import { useMontagem } from '../src/useMontagem'

const sorte = () => 0.5

describe('data/montagem.json', () => {
  it('só tem peças que existem, sem repetir, e a base não se monta', () => {
    expect(montagens.length).toBeGreaterThanOrEqual(3)
    for (const m of montagens) {
      const ids = pecasDe(m)
      expect([...ids, ...m.base].filter((id) => !pecaPorId.has(id)), m.id).toEqual([])
      expect(new Set(ids).size, m.id).toBe(ids.length)
      expect(ids.filter((id) => m.base.includes(id)), m.id).toEqual([])
    }
  })

  it('as peças espalham ao lado do carro, no chão e sem se sobrepor', () => {
    for (const m of montagens) {
      const caixas = Object.entries(espalhar(pecasDe(m), sorte)).map(([id, d]) => {
        const c = caixaDe(pecaPorId.get(id)!)
        return { id, meio: c.meio, centro: c.centro.map((v, i) => v + d[i]) }
      })
      for (const a of caixas) {
        expect(a.centro[2] + a.meio[2], a.id).toBeLessThanOrEqual(BORDA_Z + 1e-6)
        expect(a.centro[1] - a.meio[1], a.id).toBeGreaterThan(0)
        for (const b of caixas)
          if (a !== b)
            expect([0, 2].some((i) => Math.abs(a.centro[i] - b.centro[i]) >= a.meio[i] + b.meio[i]), `${a.id}/${b.id}`).toBe(true)
      }
    }
  })
})

describe('ordem e encaixe', () => {
  const m = montagemPorId.get('freio_diant_e')!

  it('encaixa só perto do lugar', () => {
    expect(encaixa([0, RAIO_ENCAIXE - 1, 0])).toBe(true)
    expect(encaixa([RAIO_ENCAIXE, RAIO_ENCAIXE, 0])).toBe(false)
  })

  it('sabe o que vem antes e dá a dica', () => {
    expect(faltamAntes(m, 'roda_diant_e', [])).toEqual(['disco_diant_e', 'pinca_e'])
    expect(faltamAntes(m, 'pinca_e', ['disco_diant_e'])).toEqual([])
    expect(proximas(m, ['disco_diant_e'])).toEqual(['pinca_e'])
    expect(dicaDe(m, 'disco_diant_e', [])).toMatch(/esta peça vem antes de/)
    expect(dicaDe(m, 'roda_diant_e', [])).toMatch(/antes desta peça vem/)
  })
})

describe('rodada', () => {
  const estado = () => useMontagem.getState()
  const levar = (id: string, d: [number, number, number] = [0, 0, 0]) => {
    estado().pegar(id)
    estado().mover(d)
    estado().soltar()
  }
  beforeEach(() => {
    estado().fechar()
    useStore.setState({ elevador: true })
  })

  it('desce o carro ao abrir e devolve o elevador ao sair', () => {
    estado().abrir()
    expect(useStore.getState().elevador).toBe(false)
    estado().fechar()
    expect(useStore.getState().elevador).toBe(true)
  })

  it('conta as encaixadas, recusa fora de ordem e termina com o tempo', () => {
    estado().abrir()
    estado().escolher('freio_diant_e')
    estado().comecar()
    expect(Object.keys(estado().soltas)).toHaveLength(3)
    const longe = estado().soltas.roda_diant_e
    levar('roda_diant_e')
    expect(estado()).toMatchObject({ erros: 1, colocadas: [] })
    expect(estado().soltas.roda_diant_e).toEqual(longe)
    levar('disco_diant_e', [900, 0, 0])
    expect(estado().soltas.disco_diant_e).toEqual([900, 0, 0])
    for (const id of ['disco_diant_e', 'pinca_e', 'roda_diant_e']) levar(id, [20, 20, 20])
    expect(estado().fase).toBe('fim')
    expect(estado().colocadas).toHaveLength(3)
    expect(estado().duracao).toBeGreaterThanOrEqual(0)
  })
})

describe('arraste do volante', () => {
  it('segue o ponteiro pelo caminho curto, inclusive na volta do círculo', () => {
    expect(giroArrastado(0, Math.PI / 2)).toBeCloseTo(90)
    expect(giroArrastado(3.1, -3.1)).toBeCloseTo(((2 * Math.PI - 6.2) * 180) / Math.PI)
  })
})
