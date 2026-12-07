/**
 * Poses das peças de malha (STL) do lote 20 que se mexem: as polias, o prato da embreagem do compressor e a válvula do
 * termostato. As peças procedurais (boia, ventilador do evaporador...) se mexem pelas `anim` de data/mecanica20.json.
 * A conta de cada giro e de cada curso está em src/mecanica20.ts; aqui só viram matrizes (metros, referencial do carro).
 */
import { Matrix4, Vector3 } from 'three'
import { pecas } from './data'
import { FOLGA_EMBREAGEM_AC_MM, LEVANTE_TERMOSTATO_MM, estadoMecanica, fasesDeGiro } from './mecanica20'

const MM = 0.001
const X = new Vector3(1, 0, 0)
const posDe = (id: string) => pecas.find((p) => p.id === id)!.geo.pos as [number, number, number]
const mover = (x: number, y: number, z: number) => new Matrix4().makeTranslation(x * MM, y * MM, z * MM)
/** Giro (voltas) em torno do eixo x que passa por `p` (mm). */
const giroX = (p: number[], voltas: number) =>
  mover(p[0], p[1], p[2]).multiply(new Matrix4().makeRotationAxis(X, -voltas * 2 * Math.PI)).multiply(mover(-p[0], -p[1], -p[2]))

/** Poses do quadro, a partir do estado do simulador (A/C, motor, temperatura do líquido). */
export function posesMecanica20(): Map<string, Matrix4> {
  const m = new Map<string, Matrix4>()
  const f = fasesDeGiro.atual
  const eixoCompressor = posDe('compressor_ar')
  const eixoBomba = posDe('bomba_direcao_hidraulica')
  m.set('polia_compressor_ar', giroX(eixoCompressor, f.motor))
  m.set('polia_bomba_direcao', giroX(eixoBomba, f.motor))
  // o prato só é puxado até a polia (e gira com ela) com o A/C ligado e o motor girando
  if (estadoMecanica.acoplado) m.set('embreagem_compressor_ar', mover(-FOLGA_EMBREAGEM_AC_MM, 0, 0).multiply(giroX(eixoCompressor, f.motor)))
  m.set('valvula_termostatica', mover(LEVANTE_TERMOSTATO_MM * estadoMecanica.termostato, 0, 0))
  return m
}
