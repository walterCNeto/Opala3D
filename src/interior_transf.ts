/**
 * Transformações animadas do interior (lote 19): puras, só dependem do three, e rodam também no node
 * (tools/lote19_exportar.mjs usa as mesmas contas para posar os bancos, a manivela etc. nos extremos).
 *
 * Convenção: a geometria de cada grupo está modelada na pose em que a transformação vale zero; o valor da fonte (0 a 1)
 * leva o ângulo (ou o deslocamento) de `de` a `ate`.
 */
import { Matrix4, Vector3 } from 'three'
import type { Anim, Transf, V3 } from './acabamento_geom'

const MM = 0.001
const RAD = Math.PI / 180

/** Matriz (em metros) de uma transformação com o valor `f` da fonte. */
export function matrizDe(t: Transf, f: number): Matrix4 {
  if (t.rot) {
    const ang = (t.rot.de + (t.rot.ate - t.rot.de) * f) * RAD
    const c = new Vector3(...t.rot.c).multiplyScalar(MM)
    const eixo = new Vector3(...t.rot.eixo).normalize()
    return new Matrix4()
      .makeTranslation(c.x, c.y, c.z)
      .multiply(new Matrix4().makeRotationAxis(eixo, ang))
      .multiply(new Matrix4().makeTranslation(-c.x, -c.y, -c.z))
  }
  const d = t.desl!
  return new Matrix4().makeTranslation(
    (d.de[0] + (d.ate[0] - d.de[0]) * f) * MM,
    (d.de[1] + (d.ate[1] - d.de[1]) * f) * MM,
    (d.de[2] + (d.ate[2] - d.de[2]) * f) * MM,
  )
}

/** A lista inteira: a primeira transformação é a mais interna (aplicada primeiro ao ponto). */
export function matrizDoGrupo(ts: Transf[], valor: (fonte: string) => number): Matrix4 {
  const m = new Matrix4()
  for (const t of ts) m.premultiply(matrizDe(t, valor(t.fonte)))
  return m
}

/** Lado D de uma transformação do lado E (z -> -z): o eixo de giro é um pseudovetor e a fonte "..._e" vira "..._d". */
export function espelharTransf(t: Transf): Transf {
  const fonte = t.fonte.replace(/_e$/, '_d')
  const z = (v: V3): V3 => [v[0], v[1], -v[2]]
  if (t.rot) return { fonte, rot: { ...t.rot, c: z(t.rot.c), eixo: [-t.rot.eixo[0], -t.rot.eixo[1], t.rot.eixo[2]] } }
  return { fonte, desl: { de: z(t.desl!.de), ate: z(t.desl!.ate) } }
}

export function espelharAnim(a: Anim): Anim {
  return {
    ...(a.transf && { transf: a.transf.map(espelharTransf) }),
    ...(a.luz && { luz: { ...a.luz, fonte: a.luz.fonte.replace(/_e$/, '_d') } }),
  }
}

/** Nome do grupo na peça "_d": o mesmo da "_e". */
export const animDoLado = (anim: Record<string, Anim> | undefined, espelho: boolean) =>
  anim && Object.fromEntries(Object.entries(anim).map(([g, a]) => [g, espelho ? espelharAnim(a) : a]))

/** Valor (de `de` a `ate`) que a transformação assume com o valor `f` da fonte, no número que a descreve (graus ou mm). */
export const valorDaTransf = (t: Transf, f: number): number =>
  t.rot ? t.rot.de + (t.rot.ate - t.rot.de) * f : Math.hypot(...(t.desl!.de.map((a, i) => a + (t.desl!.ate[i] - a) * f) as V3))
