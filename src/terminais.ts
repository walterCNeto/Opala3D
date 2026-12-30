/**
 * Abraçadeiras (rosca sem fim) e porcas de conexão das pontas das linhas, procedurais. Comprimentos em mm; as geometrias
 * saem em metros, centradas no eixo y (a linha), com o parafuso da abraçadeira em +z.
 */
import { BoxGeometry, BufferGeometry, CylinderGeometry, LatheGeometry, Vector2 } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { comprimentoDaPorca, larguraDaAbracadeira, type TerminalLinha } from './linhas'

const MM = 1 / 1000

/** Anel de seção retangular em volta do eixo y. */
function anel(ri: number, re: number, altura: number, lados: number) {
  const h = altura / 2
  return new LatheGeometry([new Vector2(ri, -h), new Vector2(re, -h), new Vector2(re, h), new Vector2(ri, h), new Vector2(ri, -h)], lados)
}

/** Cinta, caixa do sem-fim e a cabeça sextavada do parafuso, tangente à cinta. */
function abracadeira(d: number): BufferGeometry[] {
  const r = d / 2 + 0.3
  const largura = larguraDaAbracadeira(d)
  const caixa = new BoxGeometry(8, largura, 4.5)
  caixa.translate(0, 0, r + 2.6)
  const cabeca = new CylinderGeometry(2.8, 2.8, 4, 6)
  cabeca.rotateZ(Math.PI / 2)
  cabeca.translate(6, 0, r + 2.6)
  return [anel(r, r + 0.9, largura, 28), caixa, cabeca]
}

/** Porca sextavada vazada pelo tubo, com o ressalto do lado do bocal. */
function porca(d: number): BufferGeometry[] {
  const c = comprimentoDaPorca(d)
  const re = 0.62 * Math.max(1.15 * d, d + 3)
  return [anel(d / 2 - 0.2, re, 0.7 * c, 6), anel(d / 2 - 0.2, 0.8 * re, c, 16)]
}

const cache = new Map<string, BufferGeometry>()

export function geometriaDoTerminal(tipo: TerminalLinha['tipo'], d: number): BufferGeometry {
  const chave = `${tipo}|${d}`
  let g = cache.get(chave)
  if (!g) {
    g = mergeGeometries((tipo === 'abracadeira' ? abracadeira(d) : porca(d)).map((p) => p.toNonIndexed()))!
    g.scale(MM, MM, MM)
    g.computeBoundingSphere()
    cache.set(chave, g)
  }
  return g
}
