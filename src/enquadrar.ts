import { pecas } from './data'
import { Box3, Mesh, Raycaster, Vector3, type Intersection, type Object3D, type Plane } from 'three'

/** Peças da carroceria: ficam transparentes no raio-X. */
export const ID_CASCA = new Set([
  'monobloco',
  'assoalho',
  'assoalho_tras',
  ...pecas.filter((p) => p.sistema === 'carroceria').map((p) => p.id),
])

export const OPACIDADE_RAIOX = 0.12

const CIMA = new Vector3(0, 1, 0)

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

/** Giros (graus, em torno da vertical) tentados a partir da direção atual do olhar. */
export const GIROS_CANDIDATOS = [0, 25, -25, 50, -50, 75, -75, 105, -105, 140, -140, 180]
const FOLGA_CAMERA = 0.35 // m — mais perto que isso a estrutura toma a vista mesmo sem tapar o alvo

const malhasDe = (raizes: Object3D[]) => {
  const malhas: Mesh[] = []
  for (const r of raizes)
    r.traverse((o) => {
      if ((o as Mesh).isMesh) malhas.push(o as Mesh)
    })
  return malhas
}

/** Centro da caixa e seis pontos em volta dele (fração do tamanho). */
function amostras(caixa: Box3, fracao: number): Vector3[] {
  const centro = caixa.getCenter(new Vector3())
  const meio = caixa.getSize(new Vector3()).multiplyScalar(fracao)
  const pontos = [centro]
  for (const eixo of ['x', 'y', 'z'] as const)
    for (const s of [-1, 1]) {
      const p = centro.clone()
      p[eixo] += s * meio[eixo]
      pontos.push(p)
    }
  return pontos
}

/** true se algum raio do alvo (ou das peças) até a câmera bate num obstáculo, ou se a câmera cola num deles. */
function obstruida(olho: Vector3, pontos: Vector3[], malhas: Mesh[]): boolean {
  if (malhas.some((m) => new Box3().setFromObject(m).distanceToPoint(olho) < FOLGA_CAMERA)) return true
  const raio = new Raycaster()
  return pontos.some((p) => {
    const dir = olho.clone().sub(p)
    raio.set(p, dir.clone().normalize())
    raio.far = dir.length()
    const acertos: Intersection[] = []
    for (const m of malhas) Mesh.prototype.raycast.call(m, raio, acertos)
    return acertos.length > 0
  })
}

/**
 * Posição da câmera a `dist` do centro das peças: a direção atual ou o primeiro giro dela sem o
 * elevador na frente. Se nenhum servir, fica a direção atual com livre = false. `limitar` traz cada
 * posição candidata para dentro das paredes do cenário.
 */
export function escolherVista(
  dir: Vector3,
  dist: number,
  pecas: Box3[],
  obstaculos: Object3D[],
  limitar?: (camera: Vector3, alvo: Vector3) => void,
) {
  const centro = pecas.reduce((u, b) => u.union(b), new Box3()).getCenter(new Vector3())
  const pontos = [centro, ...pecas.flatMap((b) => amostras(b, 0.4))]
  const malhas = malhasDe(obstaculos)
  const posicao = (giro: number) => {
    const p = centro.clone().addScaledVector(dir.clone().applyAxisAngle(CIMA, (giro * Math.PI) / 180), dist)
    p.y = Math.max(p.y, 0.15) // acima do piso
    limitar?.(p, centro.clone())
    return p
  }
  for (const giro of GIROS_CANDIDATOS) {
    const para = posicao(giro)
    if (!obstruida(para, pontos, malhas)) return { para, livre: true }
  }
  return { para: posicao(0), livre: false }
}

/** Partes do elevador à vista na cena (marcadas com userData.elevador). */
export function partesDoElevador(cena: Object3D): Object3D[] {
  const out: Object3D[] = []
  cena.traverse((o) => {
    if (o.userData.elevador && o.visible) out.push(o)
  })
  return out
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
  const pontos = amostras(peca, 0.3)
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
