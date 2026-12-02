import { Box3, Vector3 } from 'three'
import { beforeEach, describe, expect, it } from 'vitest'
import { DURACAO_PULSO } from '../src/enquadrar'
import { OPACIDADE_ESMAECIDA, idsEmFoco, passoFoco } from '../src/foco'
import { useStore } from '../src/store'

const inicial = useStore.getState()
const estado = () => useStore.getState()
const emFoco = () => idsEmFoco(estado().isolado, estado().destaque, performance.now())

describe('modo foco', () => {
  beforeEach(() => useStore.setState(inicial, true))

  it('dura o pulso; o isolamento não expira', () => {
    const d = { ids: ['a'], inicio: 1000 }
    expect(idsEmFoco(null, d, 1000)).toEqual(['a'])
    expect(idsEmFoco(null, d, 1000 + DURACAO_PULSO * 1000)).toBeNull()
    expect(idsEmFoco(['b'], d, 1e9)).toEqual(['b'])
    expect(idsEmFoco(null, null, 0)).toBeNull()
  })

  it('transição gradual entre 1 e a opacidade esmaecida, sem passar do alvo', () => {
    const meio = passoFoco(1, OPACIDADE_ESMAECIDA, 0.1)
    expect(meio).toBeLessThan(1)
    expect(meio).toBeGreaterThan(OPACIDADE_ESMAECIDA)
    expect(passoFoco(meio, OPACIDADE_ESMAECIDA, 5)).toBe(OPACIDADE_ESMAECIDA)
    expect(passoFoco(meio, 1, 5)).toBe(1)
  })

  it('Isolar mantém o par destacado; um novo destaque leva o foco junto', () => {
    estado().verNo3D(['ponta_eixo_e', 'ponta_eixo_d'])
    estado().isolar()
    expect(estado().isolado).toEqual(['ponta_eixo_e', 'ponta_eixo_d'])
    estado().verNo3D(['volante'])
    expect(emFoco()).toEqual(['volante'])
  })

  it('Isolar uma peça fora do destaque isola só ela', () => {
    estado().selecionar('radiador')
    estado().isolar()
    expect(estado().isolado).toEqual(['radiador'])
  })

  it('Mostrar tudo encerra isolamento e pulso, e o próximo destaque ainda é um pedido novo', () => {
    estado().verNo3D(['volante'])
    const n = estado().destaque!.n
    estado().isolar()
    estado().mostrarTudo()
    expect(emFoco()).toBeNull()
    estado().verNo3D(['volante'])
    expect(estado().destaque!.n).toBe(n + 1)
  })

  it('o corte só é movido (com aviso) se estiver ativo e cortar a caixa', () => {
    const caixa = new Box3(new Vector3(0, 0, 0), new Vector3(1, 1, 1))
    estado().mostrarNoCorte(caixa)
    expect([estado().corteX, estado().avisoCorte]).toEqual([0, 0])
    estado().setCorteX(0.5)
    estado().mostrarNoCorte(caixa)
    expect(estado().corteX).toBe(1.05)
    expect(estado().avisoCorte).toBeGreaterThan(0)
  })
})
