import { Matrix4, Vector3 } from 'three'
import { beforeEach, describe, expect, it } from 'vitest'
import { figuras, itemDoCatalogo, pecas } from '../src/data'
import {
  AUX_REPOUSO,
  BOMBA_PARADA,
  CFG,
  CONJUNTOS_AUX,
  CONJUNTOS_AUXILIARES,
  DURACAO_PARTIDA,
  IDS_AUXILIARES,
  LIMIAR_2,
  RELACAO_PARTIDA,
  anguloEixoDistribuidor,
  anguloRotor,
  avanco,
  bendixEngrenado,
  borboletas,
  cilindroDoRotor,
  engrenamento,
  estadoPartida,
  faseDe,
  passoBomba,
  platinadoAberto,
  posesAuxiliares,
  rpmAlternador,
  tensaoCarga,
  type EstadoAux,
} from '../src/auxiliares'
import { circuitoPorId, circuitosDaPeca } from '../src/circuitos'
import { ORDEM_IGNICAO } from '../src/motor'
import { CONJUNTO_DA_PECA } from '../src/transmissao'
import { estadoAux, useAuxiliares } from '../src/useAuxiliares'
import { useMotor } from '../src/useMotor'

const peca = (id: string) => pecas.find((p) => p.id === id)!
const poses = (e: Partial<EstadoAux>) => posesAuxiliares({ ...AUX_REPOUSO, ...e })
/** Giro (graus) de uma pose em torno do eixo y. */
const giroY = (m: Matrix4) => {
  const v = new Vector3(1, 0, 0).transformDirection(m)
  return (Math.atan2(-v.z, v.x) * 180) / Math.PI
}

describe('dados dos auxiliares', () => {
  it('ids únicos, todos no parts.json e cada peça num só conjunto', () => {
    const ids = pecas.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(new Set(IDS_AUXILIARES).size).toBe(IDS_AUXILIARES.length)
    for (const c of CONJUNTOS_AUXILIARES)
      for (const id of Object.keys(CONJUNTOS_AUX[c].deslocamento)) {
        expect(peca(id), id).toBeDefined()
        expect(CONJUNTO_DA_PECA[id], id).toBe(c)
      }
  })

  it('todo itens_ref existe no catálogo; o distribuidor vem da fig. 363', () => {
    const refs = IDS_AUXILIARES.flatMap((id) => (peca(id).itens_ref ?? []).map((ref) => ({ id, ref })))
    expect(refs.length).toBeGreaterThan(30)
    expect(refs.filter(({ ref }) => !itemDoCatalogo(ref, figuras))).toEqual([])
    expect(peca('dist_rotor').itens_ref).toEqual(['363:2'])
    expect(peca('dist_came').itens_ref).toEqual(['363:10'])
    // o modelo do carburador não foi confirmado: peças novas sem item e estimadas
    for (const id of IDS_AUXILIARES.filter((i) => i.startsWith('carb_'))) {
      expect(peca(id).itens_ref, id).toBeUndefined()
      expect(peca(id).estimado, id).toBe(true)
    }
  })

  it('liga ignição, carga e partida aos circuitos, com a ressalva da ignição eletrônica', () => {
    for (const { circuito } of Object.values(CFG.ligacoes)) expect(circuitoPorId.get(circuito)).toBeDefined()
    expect(circuitoPorId.get(CFG.ligacoes.ignicao.circuito)!.edicao_antiga).toMatch(/eletrônica/)
    expect(circuitosDaPeca('dist_rotor').map((c) => c.id)).toContain('L')
    expect(circuitosDaPeca('alt_estator').map((c) => c.id)).toContain('M')
    expect(circuitosDaPeca('partida_solenoide').map((c) => c.id)).toContain('L')
  })
})

describe('carburador', () => {
  it('o 2º estágio só abre depois que o 1º passa do limiar', () => {
    for (let a = 0; a <= 1.0001; a += 0.01) {
      const [b1, b2] = borboletas(a)
      if (a <= LIMIAR_2 + 1e-9) expect(b2).toBeCloseTo(0, 9)
      else {
        expect(b2).toBeGreaterThan(0)
        expect(b1).toBeGreaterThan(LIMIAR_2 * CFG.carburador.borboleta.angulo_max_graus[0])
      }
    }
    expect(borboletas(1)).toEqual(CFG.carburador.borboleta.angulo_max_graus)
  })

  it('a bomba só solta o jato numa abertura rápida', () => {
    let lenta = BOMBA_PARADA
    for (let i = 1; i <= 100; i++) lenta = passoBomba(lenta, i / 100, 0.05)
    expect(lenta.jato).toBe(0)
    let rapida = passoBomba(BOMBA_PARADA, 0.6, 0.016)
    expect(rapida.jato).toBe(1)
    for (let i = 0; i < 100; i++) rapida = passoBomba(rapida, 0.6, 0.016)
    expect(rapida.jato).toBe(0)
  })
})

describe('ignição', () => {
  it('o eixo do distribuidor gira a meia rotação do virabrequim', () => {
    expect(anguloEixoDistribuidor(720)).toBe(360)
    for (const v of [30, 100, 250]) expect(giroY(poses({ virabrequim: v }).get('dist_eixo')!)).toBeCloseTo(v / 2, 6)
  })

  it('o rotor aponta o cabo do cilindro da vez, na ordem 1-5-3-6-2-4', () => {
    expect(ORDEM_IGNICAO).toEqual([1, 5, 3, 6, 2, 4])
    expect(ORDEM_IGNICAO.map((_, i) => cilindroDoRotor(i * 120))).toEqual([1, 5, 3, 6, 2, 4])
    for (const cil of ORDEM_IGNICAO) {
      const torre = CFG.distribuidor.torres_graus[String(cil) as '1']
      expect((((anguloRotor(faseDe(cil)) - torre) % 360) + 360) % 360).toBeCloseTo(0, 6)
    }
  })

  it('o platinado abre uma vez por faísca, começando no avanço antes do PMS', () => {
    for (const total of [10, 34]) {
      let aberturas = 0
      for (let v = 0; v < 720; v++) if (!platinadoAberto(v - 1, total) && platinadoAberto(v, total)) aberturas++
      expect(aberturas).toBe(6)
      expect(platinadoAberto(120 - total - 1, total)).toBe(false)
      expect(platinadoAberto(120 - total + 5, total)).toBe(true)
    }
  })

  it('o avanço soma o inicial, o centrífugo (rotação) e o do vácuo (carga parcial)', () => {
    expect(avanco(0.3, 0).total).toBe(CFG.distribuidor.avanco.inicial)
    expect(avanco(0, 4000).centrifugo).toBeGreaterThan(avanco(0, 1500).centrifugo)
    expect(avanco(0.35, 2500).vacuo).toBe(CFG.distribuidor.avanco.vacuo_max)
    expect(avanco(1, 2500).vacuo).toBe(0)
    const abertos = (rpm: number) => Math.abs(giroY(poses({ rpm }).get('dist_contrapeso_1')!))
    expect(abertos(4000)).toBeGreaterThan(abertos(1000))
  })
})

describe('partida e carga', () => {
  beforeEach(() => {
    useAuxiliares.getState().reiniciar()
    useMotor.setState({ girando: false, rpm: 60, angulo: 0 })
  })

  it('o Bendix só engrena com o solenoide acionado', () => {
    expect(engrenamento(0)).toBe(0)
    expect(bendixEngrenado(0)).toBe(false)
    expect(bendixEngrenado(1)).toBe(true)
    const x = (s: number) => new Vector3().setFromMatrixPosition(poses({ solenoide: s, pinhao: 0 }).get('partida_pinhao')!).x
    expect(x(0)).toBeCloseTo(0, 9)
    expect(x(1)).toBeCloseTo(-CFG.partida.pinhao.curso / 1000, 9)
    for (let t = 0; t <= DURACAO_PARTIDA; t += 0.05) {
      const e = estadoPartida(t)
      if (e.girandoVolante) expect(e.solenoide).toBe(1)
    }
  })

  it('dar partida: engrena, gira o motor, o motor pega e o Bendix recua', () => {
    useAuxiliares.getState().darPartida()
    expect(useMotor.getState().girando).toBe(false)
    let engrenado = false
    for (let t = 0; t < DURACAO_PARTIDA + 0.2; t += 0.05) {
      useAuxiliares.getState().avancar(0.05)
      useMotor.getState().avancar(0.05)
      engrenado ||= bendixEngrenado(estadoAux().solenoide)
    }
    expect(engrenado).toBe(true)
    expect(useAuxiliares.getState().partida).toBeNull()
    expect(estadoAux().solenoide).toBe(0)
    expect(useMotor.getState()).toMatchObject({ girando: true, rpm: CFG.partida.rpm_demo.lenta })
    expect(RELACAO_PARTIDA).toBeCloseTo(80 / 11)
  })

  it('fechar no meio da partida devolve o motor parado', () => {
    useAuxiliares.getState().darPartida()
    useAuxiliares.getState().avancar(1)
    expect(useMotor.getState().girando).toBe(true)
    useAuxiliares.getState().reiniciar()
    expect(useMotor.getState()).toMatchObject({ girando: false, rpm: 60 })
  })

  it('o alternador gira pela correia e a tensão sobe com a rotação', () => {
    expect(rpmAlternador(1000)).toBeCloseTo(1000 * CFG.alternador.relacao_correia)
    expect(tensaoCarga(0, false)).toBe(CFG.eletrica.bateria_v)
    expect(tensaoCarga(0, true)).toBe(CFG.eletrica.partida_v)
    expect(tensaoCarga(3000, false)).toBe(CFG.eletrica.regulada_v)
  })
})
