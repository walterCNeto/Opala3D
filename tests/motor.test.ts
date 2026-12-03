import { readFileSync } from 'node:fs'
import { Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { pecas, pecasDoItem, rawVeiculo } from '../src/data'
import {
  BIELA,
  CILINDROS,
  acenderClaroes,
  EIXO_TUCHO,
  LEVANTE_VALVULA,
  ORDEM_IGNICAO,
  RAIO_MANIVELA,
  RAZAO_BALANCIM,
  alturaPino,
  ehMovelInterna,
  faiscando,
  faseCilindro,
  levanteValvula,
  moente,
  poseInstancia,
  posePeca,
  tempoCilindro,
  type Pose,
  mostrarClaroes,
} from '../src/motor'
import { useMotor } from '../src/useMotor'

const peca = (id: string) => pecas.find((p) => p.id === id)!
const EIXO_Y = peca('virabrequim').geo.pos[1]
const ANGULOS = Array.from({ length: 144 }, (_, i) => i * 5)
const aplicar = (pose: Pose, p: Vector3) => p.clone().applyAxisAngle(new Vector3(1, 0, 0), pose.rotX).add(new Vector3(...pose.t))
const pinoDoPistao = (c: number) => new Vector3(...peca(`pistao_${c}`).geo.pos)
const moenteDoModelo = (c: number) => new Vector3(...peca(`biela_${c}`).geo.pos)

describe('posição do pistão', () => {
  it('nos pontos mortos vale biela ± raio, e o curso é o do motor', () => {
    expect(alturaPino(0)).toBeCloseTo(BIELA + RAIO_MANIVELA, 9)
    expect(alturaPino(180)).toBeCloseTo(BIELA - RAIO_MANIVELA, 9)
    expect(alturaPino(0) - alturaPino(180)).toBeCloseTo(rawVeiculo.motor.curso_mm, 9)
    expect(alturaPino(360)).toBeCloseTo(alturaPino(0), 9)
  })

  it('o pino fica sempre a um comprimento de biela do moente', () => {
    for (const a of ANGULOS) {
      const [y, z] = moente(a)
      expect(Math.hypot(y, z)).toBeCloseTo(RAIO_MANIVELA, 9)
      expect(Math.hypot(alturaPino(a) - y, z)).toBeCloseTo(BIELA, 9)
    }
  })

  it('a 90° o pistão já desceu mais da metade do curso (cinemática exata, não senoidal)', () => {
    expect(alturaPino(90)).toBeCloseTo(Math.sqrt(BIELA ** 2 - RAIO_MANIVELA ** 2), 9)
    expect(alturaPino(0) - alturaPino(90)).toBeGreaterThan(RAIO_MANIVELA)
  })
})

describe('fases dos cilindros', () => {
  it('explodem a cada 120° na ordem 1-5-3-6-2-4', () => {
    expect(ORDEM_IGNICAO).toEqual([1, 5, 3, 6, 2, 4])
    const ordem = [0, 120, 240, 360, 480, 600].map((a) => CILINDROS.filter((c) => faiscando(a, c)))
    expect(ordem).toEqual(ORDEM_IGNICAO.map((c) => [c]))
  })

  it('parado, o 3D acende exatamente as velas que o painel marca, inclusive em 0°', () => {
    const velas = peca('velas').instancias!
    const claroes = velas.map(() => ({ visible: false }))
    const acesas = () => velas.filter((_, k) => claroes[k].visible).map((v) => v.cil)
    useMotor.getState().setAngulo(0)
    expect(useMotor.getState().girando).toBe(false)
    acenderClaroes(claroes, velas, useMotor.getState().angulo)
    expect(acesas()).toEqual([1])
    for (const a of [0, 20, 40, 119, 120, 600, 719]) {
      acenderClaroes(claroes, velas, a)
      expect(acesas(), `${a}°`).toEqual(velas.map((v) => v.cil).filter((c) => faiscando(a, c)))
    }
  })

  it('cada cilindro passa por explosão, escape, admissão e compressão', () => {
    for (const c of CILINDROS) {
      const inicio = ORDEM_IGNICAO.indexOf(c) * 120
      expect([10, 190, 370, 550, 730].map((d) => tempoCilindro(inicio + d, c))).toEqual([
        'explosão', 'escape', 'admissão', 'compressão', 'explosão',
      ])
    }
  })

  it('os pares 1-6, 2-5 e 3-4 sobem juntos, defasados de 120°', () => {
    for (const [a, b] of [[1, 6], [2, 5], [3, 4]])
      for (const g of ANGULOS) expect(alturaPino(faseCilindro(g, a))).toBeCloseTo(alturaPino(faseCilindro(g, b)), 9)
    const parados = [1, 2, 3].map((c) => faseCilindro(0, c) % 360)
    expect(parados.sort((x, y) => x - y)).toEqual([0, 120, 240])
  })
})

describe('abertura das válvulas', () => {
  it('fechadas na explosão, abertas no tempo delas', () => {
    expect(levanteValvula(0, 'adm')).toBe(0)
    expect(levanteValvula(0, 'esc')).toBe(0)
    expect(levanteValvula(270, 'esc')).toBeGreaterThan(0.9 * LEVANTE_VALVULA)
    expect(levanteValvula(270, 'adm')).toBe(0)
    expect(levanteValvula(450, 'adm')).toBeGreaterThan(0.9 * LEVANTE_VALVULA)
    expect(levanteValvula(450, 'esc')).toBe(0)
    expect(levanteValvula(630, 'adm')).toBe(0)
  })

  it('máximo no centro da abertura, periódica em 720° e com cruzamento pequeno no PMS', () => {
    const [abre, fecha] = rawVeiculo.motor.abertura_adm_graus
    expect(levanteValvula((abre + fecha) / 2, 'adm')).toBeCloseTo(LEVANTE_VALVULA, 9)
    expect(levanteValvula(abre, 'adm')).toBeCloseTo(0, 9)
    expect(levanteValvula(450 + 720, 'adm')).toBeCloseTo(levanteValvula(450, 'adm'), 9)
    for (const tipo of ['adm', 'esc'] as const) {
      expect(levanteValvula(360, tipo)).toBeGreaterThan(0)
      expect(levanteValvula(360, tipo)).toBeLessThan(1)
    }
  })

  it('nenhuma válvula encosta no pistão', () => {
    // folga com a válvula fechada: câmara de 12 mm menos a cabeça de 3,5 mm
    for (let a = 0; a < 720; a++)
      for (const tipo of ['adm', 'esc'] as const)
        expect(8.5 - levanteValvula(a, tipo) + alturaPino(0) - alturaPino(a)).toBeGreaterThan(1)
  })
})

describe('movimento das peças', () => {
  it('no ângulo 0 o modelo não se move', () => {
    for (const p of pecas.filter((x) => ehMovelInterna(x) && !x.instancias)) {
      const pose = posePeca(p.id, 0)!
      expect(aplicar(pose, new Vector3(...p.geo.pos)).distanceTo(new Vector3(...p.geo.pos)), p.id).toBeLessThan(1e-6)
    }
    expect(posePeca('bloco', 90)).toBeUndefined()
  })

  it('o modelo parado tem biela e pistão no lugar', () => {
    for (const c of CILINDROS) {
      expect(moenteDoModelo(c).distanceTo(pinoDoPistao(c))).toBeCloseTo(BIELA, 2)
      expect(pinoDoPistao(c).y - EIXO_Y).toBeCloseTo(alturaPino(faseCilindro(0, c)), 2)
    }
  })

  it('a biela acompanha o moente do virabrequim e o pino do pistão', () => {
    for (const c of CILINDROS) {
      const modelo = moenteDoModelo(c)
      const rot = (peca(`biela_${c}`).geo.rot![0] * Math.PI) / 180
      const olhal = modelo.clone().add(new Vector3(0, BIELA, 0).applyAxisAngle(new Vector3(1, 0, 0), rot))
      for (const a of ANGULOS) {
        const biela = posePeca(`biela_${c}`, a)!
        const noVira = aplicar(posePeca('virabrequim', a)!, modelo)
        expect(aplicar(biela, modelo).distanceTo(noVira)).toBeLessThan(0.01)
        const noPistao = aplicar(posePeca(`pistao_${c}`, a)!, pinoDoPistao(c))
        expect(aplicar(biela, olhal).distanceTo(noPistao)).toBeLessThan(0.01)
      }
    }
  })

  it('o comando gira meia volta por volta, ao contrário', () => {
    expect(posePeca('arvore_comando', 360)!.rotX).toBeCloseTo(-posePeca('virabrequim', 360)!.rotX / 2, 9)
    expect(posePeca('engrenagem_comando', 90)).toEqual(posePeca('arvore_comando', 90))
  })

  it('o ressalto empurra o tucho, o balancim inverte e a válvula desce', () => {
    const inst = peca('valvulas_adm').instancias![0]
    const angulo = 450 // cilindro 1 em plena admissão
    const v = levanteValvula(450, 'adm')
    expect(poseInstancia('valvulas_adm', inst, angulo).desloc[1]).toBeCloseTo(-v, 9)
    expect(poseInstancia('tuchos', inst, angulo).desloc[1]).toBeCloseTo((EIXO_TUCHO[0] * v) / RAZAO_BALANCIM, 9)
    // a ponta do balancim sobre a válvula, a -pivo_z dele, desce o mesmo que ela
    const { rotX } = poseInstancia('balancins', inst, angulo)
    expect(rawVeiculo.motor.balancim_pivo_z_mm * Math.sin(rotX)).toBeCloseTo(-v, 9)
    expect(poseInstancia('molas_valvulas', inst, angulo).escalaY).toBeLessThan(1)
    expect(poseInstancia('valvulas_adm', inst, 0).desloc[1]).toBeCloseTo(0, 9)
  })
})

describe('peças internas no parts.json', () => {
  it('seis pistões e bielas, doze de cada item do trem de válvulas', () => {
    for (const c of CILINDROS) expect([peca(`pistao_${c}`), peca(`biela_${c}`)].every(Boolean)).toBe(true)
    for (const id of ['molas_valvulas', 'balancins', 'varetas', 'tuchos']) expect(peca(id).instancias).toHaveLength(12)
    for (const id of ['valvulas_adm', 'valvulas_esc', 'velas']) expect(peca(id).instancias).toHaveLength(6)
  })

  it('os itens do catálogo destacam as peças', () => {
    expect(pecasDoItem('325A', 8)).toHaveLength(6)
    expect(pecasDoItem('325A', 23)).toEqual(['arvore_comando'])
    expect(pecasDoItem('326', 8)).toEqual(['engrenagem_virabrequim'])
    expect(pecasDoItem('325B', 21)).toEqual(['balancins'])
  })

  it('as engrenagens da distribuição estão engrenadas (relação 2:1 pelo entre-eixos)', () => {
    const a = peca('engrenagem_virabrequim').geo.pos
    const b = peca('engrenagem_comando').geo.pos
    const entre = Math.hypot(b[1] - a[1], b[2] - a[2])
    const raio = (id: string) => peca(id).geo.dim![1] / 2
    // raios externos passam um pouco do entre-eixos: os dentes se cruzam
    expect(raio('engrenagem_virabrequim') + raio('engrenagem_comando') - entre).toBeGreaterThan(2)
    expect(raio('engrenagem_virabrequim') + raio('engrenagem_comando') - entre).toBeLessThan(10)
    expect(a[0]).toBe(b[0])
  })
})

describe('clarão da vela', () => {
  const fechado = { raioX: false, corteAtivo: false, explodir: 0, velasVisiveis: true, carroceriaVisivel: true }

  it('só com raio-X, corte ou a carroceria escondida', () => {
    expect(mostrarClaroes(fechado)).toBe(false)
    expect(mostrarClaroes({ ...fechado, raioX: true })).toBe(true)
    expect(mostrarClaroes({ ...fechado, corteAtivo: true })).toBe(true)
    expect(mostrarClaroes({ ...fechado, carroceriaVisivel: false })).toBe(true)
  })

  it('nunca com o motor escondido ou o carro explodido', () => {
    const aberto = { ...fechado, raioX: true }
    expect(mostrarClaroes({ ...aberto, velasVisiveis: false })).toBe(false)
    expect(mostrarClaroes({ ...aberto, explodir: 0.3 })).toBe(false)
  })

  it('não atravessa a lataria: com teste de profundidade e sem ordem de desenho própria', () => {
    const fonte = readFileSync(new URL('../src/Faiscas.tsx', import.meta.url), 'utf-8')
    expect(fonte).not.toMatch(/depthTest|renderOrder/)
  })
})
