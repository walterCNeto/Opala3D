import { Box3, Mesh, Raycaster, Vector3, type Intersection, type Object3D, type Plane } from 'three'

/** Peças da carroceria: ficam transparentes no raio-X. */
export const ID_CASCA = new Set(['monobloco', 'assoalho'])

export const OPACIDADE_RAIOX = 0.12

export const DURACAO_PULSO = 2 // s
export const DURACAO_CAMERA = 0.7 // s
const PULSOS = 4

/** Intensidade emissiva (0–1) t segundos depois do pedido de destaque. */
export function intensidadePulso(t: number): number {
  if (t < 0 || t >= DURACAO_PULSO) return 0
  return Math.sin((Math.PI * PULSOS * t) / DURACAO_PULSO) ** 2
}

/** Distância (m) para uma esfera de raio r caber na vista, com folga; fov vertical em graus. */
export function distanciaEnquadrar(r: number, fov: number, aspecto: number): number {
  const v = (fov * Math.PI) / 360
  const h = Math.atan(Math.tan(v) * aspecto)
  return Math.min(20, Math.max(0.9, (1.3 * r) / Math.sin(Math.min(v, h))))
}

/** Grupos das peças presentes na cena (marcados com userData.pecaId). */
export function gruposDePecas(cena: Object3D, ids: ReadonlySet<string>): Object3D[] {
  const out: Object3D[] = []
  cena.traverse((o) => {
    if (ids.has(o.userData.pecaId)) out.push(o)
  })
  return out
}

/**
 * true se a carroceria tapa a maior parte da peça vista de `olho`: lança raios ao centro da caixa
 * e a seis pontos em volta dele. O que o plano de corte removeu não tapa.
 */
export function ocultaPelaCasca(olho: Vector3, peca: Box3, casca: Object3D[], corte: Plane | null): boolean {
  const centro = peca.getCenter(new Vector3())
  const meio = peca.getSize(new Vector3()).multiplyScalar(0.3)
  const pontos = [centro]
  for (const eixo of ['x', 'y', 'z'] as const)
    for (const s of [-1, 1]) {
      const p = centro.clone()
      p[eixo] += s * meio[eixo]
      pontos.push(p)
    }
  const malhas: Mesh[] = []
  for (const c of casca)
    c.traverse((o) => {
      // o contorno de seleção (Outlines) também é um mesh, mas não é chapa
      if ((o as Mesh).isMesh && 'emissive' in [(o as Mesh).material].flat()[0]) malhas.push(o as Mesh)
    })
  const raio = new Raycaster()
  const tapados = pontos.filter((p) => {
    const dir = p.clone().sub(olho)
    raio.set(olho, dir.clone().normalize())
    raio.far = dir.length()
    const acertos: Intersection[] = []
    // chama o raycast original: a casca pode ter o dela desligado pelo raio-X
    for (const m of malhas) Mesh.prototype.raycast.call(m, raio, acertos)
    return acertos.some((a) => !corte || corte.distanceToPoint(a.point) >= 0)
  })
  return tapados.length > pontos.length / 2
}
