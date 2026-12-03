/** Cenários em volta do carro e os limites da câmera dentro do galpão. */
import type { Vector3 } from 'three'

export type Cenario = 'oficina' | 'simples' | 'estudio'

export const CENARIOS: { id: Cenario; nome: string }[] = [
  { id: 'oficina', nome: 'Cenário: oficina' },
  { id: 'simples', nome: 'Cenário: simples' },
  { id: 'estudio', nome: 'Cenário: estúdio' },
]

export const ARQUIVO_OFICINA = 'oficina.glb'
/** HDRI interno (Poly Haven "empty warehouse 01", CC0): só para a luz e os reflexos. */
export const HDRI_OFICINA = 'hdri/armazem.hdr'

const CHAVE = 'opala.cenario'

export const ehCenario = (v: unknown): v is Cenario => CENARIOS.some((c) => c.id === v)

export function lerCenario(): Cenario {
  try {
    const v = globalThis.localStorage?.getItem(CHAVE)
    return ehCenario(v) ? v : 'oficina'
  } catch {
    return 'oficina'
  }
}

export function gravarCenario(c: Cenario) {
  try {
    globalThis.localStorage?.setItem(CHAVE, c)
  } catch {
    // armazenamento bloqueado: a escolha vale só nesta visita
  }
}

/** O que está na tela: enquanto a oficina não chega (ou se falhar), fica o cenário simples. */
export const cenarioNaTela = (escolha: Cenario, oficinaPronta: boolean): Cenario =>
  escolha === 'oficina' && !oficinaPronta ? 'simples' : escolha

/** Até onde a câmera vai dentro do galpão (m); paredes em x ±7,5 e z ±7, treliças a 4,45. */
export const INTERIOR = { x: 7.2, yMin: 0.15, yMax: 4.3, z: 6.7 }
const FOLGA_ALVO = 0.5 // o alvo fica mais para dentro, para sobrar distância até a câmera

const entre = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v))

/**
 * Traz o alvo para dentro do galpão e, se a câmera passou de uma parede, do piso ou das treliças,
 * aproxima-a do alvo na mesma direção do olhar. Muda os dois vetores; true se mudou algo.
 */
export function limitarAoGalpao(camera: Vector3, alvo: Vector3): boolean {
  const { x, yMin, yMax, z } = INTERIOR
  const antes = [camera.x, camera.y, camera.z, alvo.x, alvo.y, alvo.z]
  alvo.set(entre(alvo.x, -x + FOLGA_ALVO, x - FOLGA_ALVO), entre(alvo.y, yMin, yMax - FOLGA_ALVO), entre(alvo.z, -z + FOLGA_ALVO, z - FOLGA_ALVO))
  let t = 1
  for (const [eixo, min, max] of [['x', -x, x], ['y', yMin, yMax], ['z', -z, z]] as const) {
    const d = camera[eixo] - alvo[eixo]
    if (camera[eixo] > max) t = Math.min(t, (max - alvo[eixo]) / d)
    else if (camera[eixo] < min) t = Math.min(t, (min - alvo[eixo]) / d)
  }
  if (t < 1) camera.sub(alvo).multiplyScalar(t).add(alvo)
  return [camera.x, camera.y, camera.z, alvo.x, alvo.y, alvo.z].some((v, i) => Math.abs(v - antes[i]) > 1e-9)
}

export const FOV = 45 // graus, o da câmera do app
const FOV_MAX = 68

/** Abertura que mostra, de mais perto, o mesmo que se via com FOV a `antes` metros. */
export const fovParaCaber = (antes: number, depois: number) =>
  Math.min(FOV_MAX, (360 / Math.PI) * Math.atan(Math.tan((FOV * Math.PI) / 360) * Math.max(1, antes / depois)))
