import { Matrix4, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { figuras, itemDoCatalogo, pecas } from '../src/data'
import {
  CFG,
  CIRCUITOS,
  CONJUNTOS_DE_FREIO,
  CONJUNTOS_FREIO,
  IDS_FREIOS,
  PRESSAO_MAXIMA,
  corDoFluido,
  ehRoda,
  estadoDosFreios,
  pecasDoFluido,
  posesFreios,
  pressaoTraseira,
  type Circuito,
} from '../src/freios'
import { CONJUNTO_DA_PECA } from '../src/transmissao'

const peca = (id: string) => pecas.find((p) => p.id === id)!
const outro = (c: Circuito): Circuito => (c === 'dianteiro' ? 'traseiro' : 'dianteiro')
const direita = (id: string) => id.replace(/_e$/, '_d')

describe('dados dos freios', () => {
  it('ids únicos no parts.json já espelhado e nas listas dos freios', () => {
    const ids = pecas.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(new Set(IDS_FREIOS).size).toBe(IDS_FREIOS.length)
    for (const id of IDS_FREIOS) expect(peca(id), id).toBeDefined()
  })

  it('cada peça pertence a um só conjunto', () => {
    const todos = CONJUNTOS_DE_FREIO.flatMap((c) => Object.keys(CONJUNTOS_FREIO[c].deslocamento))
    expect(new Set(todos).size).toBe(todos.length)
    for (const c of CONJUNTOS_DE_FREIO)
      for (const id of Object.keys(CONJUNTOS_FREIO[c].deslocamento)) if (!ehRoda(id)) expect(CONJUNTO_DA_PECA[id], id).toBe(c)
  })

  it('todo itens_ref das peças dos freios existe no catálogo', () => {
    const refs = IDS_FREIOS.flatMap((id) => (peca(id).itens_ref ?? []).map((ref) => ({ id, ref })))
    expect(refs.length).toBeGreaterThan(0)
    expect(refs.filter(({ ref }) => !itemDoCatalogo(ref, figuras))).toEqual([])
  })
})

describe('espelhamento _e → _d', () => {
  const esquerdas = IDS_FREIOS.filter((id) => id.endsWith('_e'))

  it('toda peça "_e" tem a "_d" com z invertido', () => {
    expect(esquerdas.length).toBeGreaterThan(10)
    for (const id of esquerdas) {
      const [e, d] = [peca(id), peca(direita(id))]
      expect(d, direita(id)).toBeDefined()
      expect(d.geo.pos).toEqual([e.geo.pos[0], e.geo.pos[1], -e.geo.pos[2]])
    }
  })

  it('a vista explodida abre os dois lados em espelho', () => {
    for (const c of CONJUNTOS_DE_FREIO)
      for (const [id, [x, y, z]] of Object.entries(CONJUNTOS_FREIO[c].deslocamento))
        if (id.endsWith('_e')) expect(CONJUNTOS_FREIO[c].deslocamento[direita(id)], id).toEqual([x, y, -z || 0])
  })

  it('as poses com o pedal a fundo são espelhadas', () => {
    const poses = posesFreios(estadoDosFreios(1, null))
    const espelho = new Matrix4().makeScale(1, 1, -1)
    for (const [id, m] of poses) {
      if (!id.endsWith('_e')) continue
      const esperada = espelho.clone().multiply(m).multiply(espelho)
      poses.get(direita(id))!.elements.forEach((v, i) => expect(v, `${id}[${i}]`).toBeCloseTo(esperada.elements[i], 10))
    }
  })
})

describe('fluxo hidráulico', () => {
  const comando = ['pedal_freio', 'haste_servo', 'servo_freio', 'cilindro_mestre', 'valvula_freio']
  const atuador = { dianteiro: 'pinca_e', traseiro: 'cilindro_roda_tras_e' }

  it('vai em ordem do pedal ao atuador de cada circuito', () => {
    for (const c of CIRCUITOS) {
      const [tubo, flexivel] = CFG.circuitos[c].linhas
      expect(CFG.circuitos[c].fluxo).toEqual([...comando, tubo, flexivel, atuador[c]])
      for (const id of CFG.circuitos[c].fluxo) expect(peca(id), id).toBeDefined()
      for (const id of pecasDoFluido(c)) expect(peca(id), id).toBeDefined()
    }
    expect(pecasDoFluido('dianteiro').filter((id) => pecasDoFluido('traseiro').includes(id))).toEqual([])
  })

  it('cada tubo encosta no flexível na ponta do chassi', () => {
    const pontas = (id: 'tubo_freio_diant' | 'tubo_freio_tras') => CFG.tubos[id].flatMap((t) => [t[0], t[t.length - 1]])
    expect(pontas('tubo_freio_diant')).toContainEqual(CFG.flexiveis.flexivel_diant_e.chassi)
    expect(pontas('tubo_freio_tras')).toContainEqual(CFG.flexiveis.flexivel_tras_e.chassi)
  })

  it('a pressão cresce com a força, e a válvula limita a traseira', () => {
    let antes = estadoDosFreios(0, null)
    for (let i = 1; i <= 20; i++) {
      const e = estadoDosFreios(i / 20, null)
      for (const c of CIRCUITOS) expect(e.pressao[c]).toBeGreaterThanOrEqual(antes.pressao[c])
      expect(e.curso).toBeGreaterThanOrEqual(antes.curso)
      expect(e.pressao.traseiro).toBeLessThanOrEqual(e.pressao.dianteiro)
      antes = e
    }
    expect(antes.pressao.dianteiro).toBeCloseTo(PRESSAO_MAXIMA, 10)
    expect(antes.pressao.traseiro).toBeCloseTo(pressaoTraseira(PRESSAO_MAXIMA), 10)
    expect(estadoDosFreios(0, null).pressao).toEqual({ dianteiro: 0, traseiro: 0 })
  })
})

describe('falha de um circuito', () => {
  const bom = estadoDosFreios(1, null)

  for (const c of CIRCUITOS)
    it(`vazamento no ${c} zera só esse circuito; o outro segue igual e o pedal desce mais`, () => {
      const e = estadoDosFreios(1, c)
      expect(e.pressao[c]).toBe(0)
      expect(e.pressao[outro(c)]).toBeCloseTo(bom.pressao[outro(c)], 10)
      expect(e.pressao[outro(c)]).toBeGreaterThan(0)
      expect(e.cursoPedal).toBeGreaterThan(bom.cursoPedal)
      const [avanco, intacto] = c === 'dianteiro' ? (['avancoPastilha', 'avancoLona'] as const) : (['avancoLona', 'avancoPastilha'] as const)
      expect(e[avanco]).toBe(0)
      expect(e[intacto]).toBeCloseTo(bom[intacto], 10)
      expect(corDoFluido(e.pressao[c], true)).not.toBe(corDoFluido(bom.pressao[c], false))
    })

  it('as pinças ficam paradas na falha dianteira e as sapatas na traseira', () => {
    const parada = (falha: Circuito, id: string) => new Vector3().applyMatrix4(posesFreios(estadoDosFreios(1, falha)).get(id)!).length()
    expect(parada('dianteiro', 'pastilha_int_e')).toBeCloseTo(0, 10)
    expect(parada('traseiro', 'pistao_cil_frente_e')).toBeCloseTo(0, 10)
    expect(parada('traseiro', 'pastilha_int_e')).toBeGreaterThan(0)
    expect(parada('dianteiro', 'pistao_cil_frente_e')).toBeGreaterThan(0)
  })
})
