import { beforeEach, describe, expect, it } from 'vitest'
import { DURACAO_ELEVADOR, alturaDoCarro, passoElevador, seguirCarro } from '../src/elevador'
import { LIFT_H } from '../src/scene'
import { useStore } from '../src/store'

const inicial = useStore.getState()
const estado = () => useStore.getState()

describe('elevador', () => {
  beforeEach(() => useStore.setState(inicial, true))

  it('começa ligado, com o carro a 1,8 m', () => {
    expect(estado().elevador).toBe(true)
    expect(alturaDoCarro(1)).toBeCloseTo(LIFT_H)
    expect(alturaDoCarro(0)).toBe(0)
  })

  it('desce e sobe aos poucos, sem passar do fim do curso', () => {
    const meio = passoElevador(1, false, DURACAO_ELEVADOR / 2)
    expect(meio).toBeCloseTo(0.5)
    expect(passoElevador(meio, false, 10)).toBe(0)
    expect(passoElevador(meio, true, 10)).toBe(1)
  })

  it('a câmera e o alvo acompanham o carro, sem atravessar o piso', () => {
    const camera = { y: 3.6 }
    const alvo = { y: 2.4 }
    seguirCarro(camera, alvo, -0.5)
    expect([camera.y, alvo.y]).toEqual([3.1, 1.9])
    const baixa = { y: 0.5 }
    seguirCarro(baixa, alvo, -1.8)
    expect(baixa.y).toBe(0.15)
  })

  it('ver por baixo com o carro no chão só avisa; religar sobe e então olha por baixo', () => {
    estado().setElevador(false)
    estado().verPorBaixo()
    expect([estado().porBaixo, estado().avisoChao]).toEqual([0, true])
    estado().religarEVerPorBaixo()
    expect([estado().elevador, estado().avisoChao, estado().porBaixo]).toEqual([true, false, 0])
    estado().carroErguido()
    estado().carroErguido()
    expect(estado().porBaixo).toBe(1)
  })

  it('desligar de novo desiste da vista pendente', () => {
    estado().setElevador(false)
    estado().religarEVerPorBaixo()
    estado().setElevador(false)
    estado().carroErguido()
    expect(estado().porBaixo).toBe(0)
  })
})
