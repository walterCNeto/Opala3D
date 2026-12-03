import { Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import {
  BARRA_PONTA,
  CANTOS,
  CURSO_DIANT,
  CURSO_TRAS,
  DURACAO_LOMBADA,
  ELOS,
  RODA_DENTRO_MAX,
  SEM_CURSO,
  SETOR_MAX,
  VOLANTE_MAX,
  angulosRodas,
  colunaDianteira,
  colunaTraseira,
  cursosEfetivos,
  deslocamentoBarra,
  eixoTraseiro,
  extremos,
  lombada,
  pontaDeEixo,
  posesChassi,
  setorDoVolante,
  subidaDaBarra,
  suspensaoDianteira,
  tirante,
} from '../src/chassi'
import { pecas } from '../src/data'
import { quadroDoChassi, useChassi } from '../src/useChassi'

const pos = (id: string) => new Vector3(...pecas.find((p) => p.id === id)!.geo.pos)
const CURSOS = [CURSO_DIANT[0], -20, 0, 40, CURSO_DIANT[1]]
const CURSOS_TRAS = [CURSO_TRAS[0], -30, 0, 30, CURSO_TRAS[1]]
const VOLANTES = [-VOLANTE_MAX, -300, -90, 0, 90, 300, VOLANTE_MAX]
const LADOS = ['e', 'd'] as const

describe('direção', () => {
  it('volante → setor: linear, com batente; horário vira à direita', () => {
    expect(setorDoVolante(0)).toBeCloseTo(0)
    expect(setorDoVolante(VOLANTE_MAX)).toBeCloseTo(-SETOR_MAX)
    expect(setorDoVolante(-VOLANTE_MAX / 2)).toBeCloseTo(SETOR_MAX / 2)
    expect(setorDoVolante(2000)).toBeCloseTo(-SETOR_MAX)
  })

  it('a roda de dentro esterça mais, até o batente (~33°), e os dois lados são simétricos', () => {
    const esq = angulosRodas(setorDoVolante(-VOLANTE_MAX))
    expect(esq.e).toBeCloseTo(RODA_DENTRO_MAX)
    expect(esq.d).toBeGreaterThan(25)
    expect(esq.d).toBeLessThan(30)
    const dir = angulosRodas(setorDoVolante(VOLANTE_MAX))
    expect(dir.d).toBeCloseTo(-esq.e)
    expect(dir.e).toBeCloseTo(-esq.d)
    for (const v of VOLANTES.filter((v) => v)) {
      const r = angulosRodas(setorDoVolante(v))
      const [dentro, fora] = v < 0 ? [r.e, r.d] : [r.d, r.e]
      expect(Math.abs(dentro), String(v)).toBeGreaterThan(Math.abs(fora))
      expect(Math.sign(dentro)).toBe(-Math.sign(v))
    }
  })

  it('a barra central anda na ponta dos braços, e o braço intermediário a acompanha', () => {
    const poses = posesChassi(-VOLANTE_MAX, SEM_CURSO)
    const d = deslocamentoBarra(SETOR_MAX)
    expect(d.z).toBeLessThan(-70) // vira à esquerda: a barra vai para a esquerda
    for (const [id, z] of [['braco_pitman', -430], ['braco_intermediario', 430]] as const) {
      const ponta = new Vector3(1620, 286, z)
      const agora = ponta.clone().applyMatrix4(poses.get(id)!)
      expect(agora.sub(ponta).distanceTo(d), id).toBeLessThan(0.01)
    }
  })

  it('tirantes de comprimento constante, presos ao braço curvo, em todo esterço e curso', () => {
    for (const l of LADOS)
      for (const v of VOLANTES)
        for (const c of CURSOS) {
          const setor = setorDoVolante(v)
          const t = tirante(l, c, setor)
          const nome = `${l} volante ${v} curso ${c}`
          expect(t.fora.distanceTo(t.dentro), nome).toBeCloseTo(t.comprimento, 3)
          const [fora0, dentro0] = extremos(`tirante_ext_${l}`)
          expect(fora0.clone().applyMatrix4(t.matriz).distanceTo(t.fora), nome).toBeLessThan(0.01)
          expect(dentro0.clone().applyMatrix4(t.matriz).distanceTo(t.dentro), nome).toBeLessThan(0.01)
          // a junta de fora é um ponto da ponta de eixo (braço curvo)
          expect(fora0.clone().applyMatrix4(pontaDeEixo(l, c, angulosRodas(setor)[l])).distanceTo(t.fora)).toBeLessThan(0.01)
        }
  })

  it('a rótula de dentro desliza pouco na barra: até 28 mm só no esterço, 60 mm com o curso junto', () => {
    for (const l of LADOS) {
      expect(tirante(l, 0, 0).desliza).toBeCloseTo(0, 3)
      for (const v of VOLANTES) {
        expect(Math.abs(tirante(l, 0, setorDoVolante(v)).desliza), `${v}`).toBeLessThan(28)
        for (const c of CURSOS) expect(Math.abs(tirante(l, c, setorDoVolante(v)).desliza), `${v}/${c}`).toBeLessThan(60)
      }
    }
  })
})

describe('suspensão dianteira', () => {
  it('as bandejas giram nos eixos e o pivô de baixo sobe o curso', () => {
    for (const l of LADOS) {
      expect(suspensaoDianteira(l, 0).anguloInf).toBeCloseTo(0)
      expect(suspensaoDianteira(l, 0).anguloSup).toBeCloseTo(0)
      for (const c of CURSOS) expect(suspensaoDianteira(l, c).pivoInf.y).toBeCloseTo(250 + c, 3)
    }
    const alto = suspensaoDianteira('e', CURSO_DIANT[1])
    expect(Math.abs(alto.anguloInf)).toBeCloseTo(Math.asin(CURSO_DIANT[1] / 420), 4)
    expect(Math.abs(alto.anguloSup)).toBeGreaterThan(Math.abs(alto.anguloInf)) // bandeja de cima é mais curta
    expect(suspensaoDianteira('d', CURSO_DIANT[1]).anguloInf).toBeCloseTo(-alto.anguloInf)
  })

  it('pivôs sem separação: bandejas, ponta de eixo e roda ficam juntos, com qualquer esterço', () => {
    for (const l of LADOS)
      for (const c of CURSOS) {
        const s = suspensaoDianteira(l, c)
        expect(pos(`pivo_inf_${l}`).applyMatrix4(s.mInf).distanceTo(s.pivoInf)).toBeLessThan(0.01)
        expect(pos(`pivo_sup_${l}`).applyMatrix4(s.mSup).distanceTo(s.pivoSup)).toBeLessThan(0.01)
        for (const g of [-35, 0, 35]) {
          const m = pontaDeEixo(l, c, g)
          expect(pos(`pivo_inf_${l}`).applyMatrix4(m).distanceTo(s.pivoInf)).toBeLessThan(0.01)
          expect(pos(`pivo_sup_${l}`).applyMatrix4(m).distanceTo(s.pivoSup)).toBeLessThan(0.01)
        }
      }
  })

  it('a roda esterça em torno do pino: o centro recua, quase sem subir', () => {
    const roda = pos('roda_diant_e')
    const girada = roda.clone().applyMatrix4(pontaDeEixo('e', 0, 35))
    expect(girada.x).toBeLessThan(roda.x - 15) // roda de dentro: o centro recua
    expect(Math.abs(girada.y - roda.y)).toBeLessThan(8)
  })

  it('mola comprime e amortecedor encurta quando a roda sobe', () => {
    for (const id of ['mola_diant', 'amort_diant'] as const) {
      expect(colunaDianteira(id, 'e', 0).comprimento).toBeCloseTo(colunaDianteira(id, 'e', 0).livre)
      const c = CURSOS.map((v) => colunaDianteira(id, 'e', v).comprimento)
      expect([...c].sort((a, b) => b - a)).toEqual(c)
      expect(c[0] - c[c.length - 1]).toBeGreaterThan(60)
    }
  })

  it('a ponta da barra estabilizadora acompanha a bandeja do lado; o trecho dos mancais fica', () => {
    const cursos = { ...SEM_CURSO, de: CURSO_DIANT[1] }
    expect(subidaDaBarra(1590, -400, cursos)).toBe(0)
    const { x, z } = BARRA_PONTA
    expect(subidaDaBarra(x, -z, cursos)).toBeGreaterThan(0.6 * CURSO_DIANT[1])
    expect(subidaDaBarra(x, -z, cursos)).toBeLessThan(0.75 * CURSO_DIANT[1])
    expect(subidaDaBarra(x, z, cursos)).toBeCloseTo(0)
  })
})

describe('suspensão traseira', () => {
  it('o eixo sobe e desce rígido, e os cinco elos quase não mudam de comprimento', () => {
    for (const e of CURSOS_TRAS)
      for (const d of CURSOS_TRAS) {
        const { matriz, erros } = eixoTraseiro(e, d)
        for (const [i, erro] of erros.entries()) expect(Math.abs(erro), `${e}/${d} elo ${i}`).toBeLessThan(3)
        expect(pos('roda_tras_e').applyMatrix4(matriz).y - 314, `${e}/${d}`).toBeCloseTo(e, -1)
        expect(pos('roda_tras_d').applyMatrix4(matriz).y - 314, `${e}/${d}`).toBeCloseTo(d, -1)
      }
  })

  it('as pontas dos elos continuam no eixo', () => {
    const poses = posesChassi(0, { ...SEM_CURSO, te: 80, td: -60 })
    const eixo = poses.get('carcaca_eixo')!
    for (const [id, [chassi, ponta]] of Object.entries(ELOS)) {
      expect(chassi.clone().applyMatrix4(poses.get(id)!).distanceTo(chassi), id).toBeLessThan(0.01)
      expect(ponta.clone().applyMatrix4(poses.get(id)!).distanceTo(ponta.clone().applyMatrix4(eixo)), id).toBeLessThan(0.01)
    }
  })

  it('molas e amortecedores comprimem', () => {
    const eixo = eixoTraseiro(CURSO_TRAS[1], CURSO_TRAS[1]).matriz
    for (const id of ['mola_tras', 'amort_tras'] as const) {
      const c = colunaTraseira(id, 'e', eixo)
      expect(c.livre - c.comprimento).toBeGreaterThan(0.85 * CURSO_TRAS[1])
    }
  })
})

describe('conjunto', () => {
  it('parado, nada sai do lugar; cada peça movida existe', () => {
    expect(posesChassi(0, SEM_CURSO).size).toBe(0)
    const poses = posesChassi(200, { de: 40, dd: -20, te: 30, td: 10 })
    const ids = new Set(pecas.map((p) => p.id))
    expect([...poses.keys()].filter((id) => !ids.has(id))).toEqual([])
    expect(poses.has('monobloco')).toBe(false)
    expect(poses.has('travessa_diant')).toBe(false)
  })

  it('no quadro, as translações saem em metros, uma vez só mesmo nas matrizes compartilhadas', () => {
    useChassi.setState({ volante: VOLANTE_MAX, cursos: { ...SEM_CURSO, de: 40, te: 30 } })
    const emMm = posesChassi(VOLANTE_MAX, { ...SEM_CURSO, de: 40, te: 30 })
    const emM = quadroDoChassi().poses
    for (const id of ['roda_diant_e', 'disco_diant_e', 'pivo_sup_e', 'roda_tras_e', 'carcaca_eixo', 'barra_central'])
      for (const i of [12, 13, 14]) expect(emM.get(id)!.elements[i], id).toBeCloseTo(emMm.get(id)!.elements[i] / 1000, 9)
    useChassi.getState().zerar()
  })

  it('a lombada passa pelas quatro rodas em sequência e termina em repouso', () => {
    const pico = CANTOS.map((c) => {
      let melhor = 0
      for (let t = 0; t < DURACAO_LOMBADA; t += 0.01) if (lombada(t, c) > lombada(melhor, c)) melhor = t
      return melhor
    })
    expect([...pico].sort((a, b) => a - b)).toEqual(pico)
    for (const c of CANTOS) expect(lombada(DURACAO_LOMBADA, c)).toBe(0)
    expect(cursosEfetivos({ ...SEM_CURSO, de: 50 }, 0.2).de).toBe(CURSO_DIANT[1])
    expect(cursosEfetivos(SEM_CURSO, null)).toBe(SEM_CURSO)
  })
})
