import { describe, expect, it } from 'vitest'
import { carroceriaAtual, comCarroceria } from '../src/carroceria'
import { pecas } from '../src/data'

const monobloco = pecas.find((p) => p.id === 'monobloco')!

describe('escolha da carroceria', () => {
  it('sem escolha, a escaneada quando o arquivo existe; sem ele, a própria', () => {
    expect(carroceriaAtual(null, true)).toBe('escaneada')
    expect(carroceriaAtual(null, false)).toBe('propria')
    expect(carroceriaAtual(null, undefined)).toBeUndefined()
  })

  it('a escolha vale, menos a escaneada quando o arquivo não existe', () => {
    expect(carroceriaAtual('propria', true)).toBe('propria')
    expect(carroceriaAtual('propria', undefined)).toBe('propria')
    expect(carroceriaAtual('escaneada', false)).toBe('propria')
  })

  it('só o monobloco troca de malha, mantendo o id (raio-X, corte, foco e clique)', () => {
    expect(comCarroceria(monobloco, 'propria').glb).toBe('lataria.glb#monobloco')
    expect(comCarroceria(monobloco, 'propria').id).toBe('monobloco')
    expect(comCarroceria(monobloco, 'escaneada').glb).toBe('carroceria.glb#monobloco')
    expect(comCarroceria(monobloco, undefined).glb).toBeUndefined()
    const outras = pecas.filter((p) => p !== monobloco)
    expect(outras.every((p) => comCarroceria(p, 'propria') === p)).toBe(true)
  })
})
