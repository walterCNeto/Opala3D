import { Box3, BoxGeometry, Mesh, MeshStandardMaterial, Vector3 } from 'three'
import { beforeEach, describe, expect, it } from 'vitest'
import { DURACAO_PULSO, GIROS_CANDIDATOS, escolherVista } from '../src/enquadrar'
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

describe('enquadramento sem o elevador na frente', () => {
  beforeEach(() => useStore.setState(inicial, true))

  const poste = (x: number, z: number) => {
    const m = new Mesh(new BoxGeometry(0.3, 4, 0.3), new MeshStandardMaterial())
    m.position.set(x, 0, z)
    m.updateMatrixWorld(true)
    return m
  }
  const peca = new Box3(new Vector3(-0.1, 0.9, -0.1), new Vector3(0.1, 1.1, 0.1))
  const olhar = new Vector3(0, 0, 1)

  it('mantém a direção atual quando está livre', () => {
    const { para, livre } = escolherVista(olhar, 3, [peca], [poste(2, 0)])
    expect(livre).toBe(true)
    expect(para.distanceTo(new Vector3(0, 1, 3))).toBeLessThan(1e-6)
  })

  it('gira até o primeiro candidato sem obstrução', () => {
    const { para, livre } = escolherVista(olhar, 3, [peca], [poste(0, 1.5)])
    expect(livre).toBe(true)
    expect(para.x).toBeCloseTo(3 * Math.sin((GIROS_CANDIDATOS[1] * Math.PI) / 180))
  })

  it('câmera colada na coluna também não serve', () => {
    const { para } = escolherVista(olhar, 3, [peca], [poste(0.35, 3)])
    expect(para.x).not.toBeCloseTo(0)
  })

  it('sem candidato livre, fica a direção atual e avisa', () => {
    const cerca = Array.from({ length: 72 }, (_, i) => {
      const a = (2 * Math.PI * i) / 72
      return poste(1.5 * Math.sin(a), 1.5 * Math.cos(a))
    })
    const { para, livre } = escolherVista(olhar, 3, [peca], cerca)
    expect(livre).toBe(false)
    expect(para.x).toBeCloseTo(0)
  })

  it('um novo destaque zera o pedido de esmaecer o elevador', () => {
    estado().setElevadorNaFrente(true)
    estado().verNo3D(['volante'])
    expect(estado().elevadorNaFrente).toBe(false)
  })
})
