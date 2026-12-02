import { describe, expect, it } from 'vitest'
import { respostaEhModelo } from '../src/modelos'

describe('existência de modelo (HEAD)', () => {
  it('aceita o glb', () => {
    expect(respostaEhModelo(true, 'model/gltf-binary')).toBe(true)
    expect(respostaEhModelo(true, null)).toBe(true)
  })

  it('recusa 404 e o index.html do fallback de SPA', () => {
    expect(respostaEhModelo(false, 'text/plain')).toBe(false)
    expect(respostaEhModelo(true, 'text/html; charset=utf-8')).toBe(false)
  })
})
