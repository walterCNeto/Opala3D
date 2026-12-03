import { Box3, Color, Plane, Vector3, DecrementWrapStencilOp, IncrementWrapStencilOp, NotEqualStencilFunc } from 'three'
import { describe, expect, it } from 'vitest'
import { SEM_TAMPA, contadores, coresDaTampa, materialDaTampa, quadroDaSecao } from '../src/secao'
import { useStore } from '../src/store'

const caixa = new Box3(new Vector3(1, 2, -0.3), new Vector3(1.4, 2.5, 0.1))

describe('seção preenchida', () => {
  it('vem ligada por padrão e pode ser desligada', () => {
    expect(useStore.getState().secaoPreenchida).toBe(true)
    useStore.getState().setSecaoPreenchida(false)
    expect(useStore.getState().secaoPreenchida).toBe(false)
    useStore.getState().setSecaoPreenchida(true)
  })

  it('a tampa cobre a caixa da peça no plano do corte, nos dois eixos', () => {
    const x = quadroDaSecao(caixa, 1.1, 'x')!
    x.pos.forEach((v, i) => expect(v).toBeCloseTo([1.1, 2.25, -0.1][i]))
    expect(x.giroY).toBeCloseTo(Math.PI / 2)
    expect(x.tam[0]).toBeGreaterThanOrEqual(0.4)
    expect(x.tam[1]).toBeGreaterThanOrEqual(0.5)
    const z = quadroDaSecao(caixa, 0, 'z')!
    z.pos.forEach((v, i) => expect(v).toBeCloseTo([1.2, 2.25, 0][i]))
    expect(z.giroY).toBe(0)
  })

  it('peça que o plano não atravessa não ganha tampa; a carroceria nunca', () => {
    expect(quadroDaSecao(caixa, 0.9, 'x')).toBeNull()
    expect(quadroDaSecao(caixa, 1.5, 'x')).toBeNull()
    expect(quadroDaSecao(new Box3(), 0, 'z')).toBeNull()
    expect(SEM_TAMPA.has('monobloco')).toBe(true)
  })

  it('faces de trás somam e da frente subtraem no stencil; a tampa sai onde sobra', () => {
    const [tras, frente] = contadores(new Plane())
    expect(tras.stencilZPass).toBe(IncrementWrapStencilOp)
    expect(frente.stencilZPass).toBe(DecrementWrapStencilOp)
    for (const m of [tras, frente]) expect([m.colorWrite, m.depthWrite, m.depthTest]).toEqual([false, false, false])
    const { material } = materialDaTampa(1)
    expect(material.stencilFunc).toBe(NotEqualStencilFunc)
    expect(material.stencilRef).toBe(0)
  })

  it('a hachura contrasta com a cor do material, clara ou escura', () => {
    const brilho = (c: Color) => c.r + c.g + c.b
    const escuro = coresDaTampa(new Color(0.01, 0.01, 0.01))
    expect(brilho(escuro.traco)).toBeGreaterThan(brilho(escuro.cor))
    const claro = coresDaTampa(new Color(0.7, 0.7, 0.7))
    expect(brilho(claro.traco)).toBeLessThan(brilho(claro.cor))
    expect(claro.cor.r).toBeCloseTo(0.7)
  })
})
