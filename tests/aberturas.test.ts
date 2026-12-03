import { beforeEach, describe, expect, it } from 'vitest'
import { DURACAO_ABERTURA, aberturaPorId, aberturas, anguloDe, passoAbertura, portaNoCaminho } from '../src/aberturas'
import { pecas } from '../src/data'
import { carregados, ehDetalhe, esperaDetalhe } from '../src/etapas'
import { mostrarClaroes } from '../src/motor'
import { alvos } from '../src/quiz'
import { useStore } from '../src/store'

describe('aberturas', () => {
  beforeEach(() => useStore.setState({ abertas: {}, abertura: null, selecionada: null }))

  it('a animação vai de 0 a 1 no tempo dela e volta', () => {
    expect(passoAbertura(0, true, DURACAO_ABERTURA / 2)).toBeCloseTo(0.5)
    expect(passoAbertura(0.9, true, 1)).toBe(1)
    expect(passoAbertura(0.1, false, 1)).toBe(0)
    expect(anguloDe(aberturas[0], 0)).toBeCloseTo(0)
    expect(anguloDe(aberturas[0], 1)).toBeCloseTo((aberturas[0].graus * Math.PI) / 180)
  })

  it('no chão as portas dianteiras vão a 60°; com o elevador, 28°', () => {
    for (const id of ['porta_diant_e', 'porta_diant_d']) {
      const a = aberturaPorId.get(id)!
      expect(Math.abs(anguloDe(a, 1))).toBeCloseTo((28 * Math.PI) / 180)
      expect(Math.abs(anguloDe(a, 1, 1))).toBeCloseTo((60 * Math.PI) / 180)
      expect(Math.sign(anguloDe(a, 1, 1))).toBe(Math.sign(anguloDe(a, 1)))
    }
    expect(anguloDe(aberturaPorId.get('capo')!, 1, 1)).toBeCloseTo(anguloDe(aberturaPorId.get('capo')!, 1))
    // o elevador só espera por porta dianteira aberta além do limite dele
    expect(portaNoCaminho({ porta_diant_e: true }, 0.5)).toBe(true)
    expect(portaNoCaminho({ porta_diant_e: true }, 0)).toBe(false)
    expect(portaNoCaminho({ capo: true, porta_tras_e: true }, 1)).toBe(false)
  })

  it('selecionar uma abertura leva o monobloco; trocar de peça a solta', () => {
    useStore.getState().selecionarAbertura('capo')
    expect(useStore.getState()).toMatchObject({ selecionada: 'monobloco', abertura: 'capo' })
    useStore.getState().selecionar('bloco')
    expect(useStore.getState().abertura).toBeNull()
  })

  it('abre uma a uma ou todas', () => {
    useStore.getState().alternarAbertura('capo')
    expect(useStore.getState().abertas).toEqual({ capo: true })
    useStore.getState().abrirTudo(true)
    expect(aberturas.every((a) => useStore.getState().abertas[a.id])).toBe(true)
    useStore.getState().abrirTudo(false)
    expect(Object.values(useStore.getState().abertas).some(Boolean)).toBe(false)
  })

  it('com o capô aberto o clarão da vela aparece sem raio-X', () => {
    const fechado = { raioX: false, corteAtivo: false, explodir: 0, velasVisiveis: true, carroceriaVisivel: true }
    expect(mostrarClaroes(fechado)).toBe(false)
    expect(mostrarClaroes({ ...fechado, capoAberto: true })).toBe(true)
  })
})

describe('carregamento em etapas', () => {
  it('antes do detalhe, o quiz só tem o que já chegou; depois, tudo', () => {
    const todos = alvos(pecas)
    const antes = carregados(todos, false)
    expect(antes.length).toBeGreaterThan(0)
    expect(antes.length).toBeLessThan(todos.length)
    const detalhe = new Set(pecas.filter(ehDetalhe).map((p) => p.id))
    expect(antes.some((a) => a.ids.some((id) => detalhe.has(id)))).toBe(false)
    expect(carregados(todos, true)).toEqual(todos)
  })

  it('o pedido de ver no 3D espera só pelas peças de detalhe', () => {
    expect(esperaDetalhe(['virabrequim'], false)).toBe(true)
    expect(esperaDetalhe(['bloco'], false)).toBe(false)
    expect(esperaDetalhe(['virabrequim'], true)).toBe(false)
  })
})
