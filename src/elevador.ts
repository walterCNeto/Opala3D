/** Elevador liga/desliga: a subida e a descida do carro. */
import { LIFT_H } from './scene'

export const DURACAO_ELEVADOR = 1.4 // s
const CAMERA_Y_MIN = 0.15 // m, acima do piso

/** Curso atual: 0 = carro no chão (sem elevador), 1 = erguido. Muda a cada quadro, fora do React. */
export const curso = { valor: 1 }

/** Avança o curso dt segundos em direção a ligado (1) ou desligado (0). */
export function passoElevador(atual: number, ligado: boolean, dt: number): number {
  const passo = dt / DURACAO_ELEVADOR
  return ligado ? Math.min(1, atual + passo) : Math.max(0, atual - passo)
}

/** Parte e chega devagar. */
export const suave = (t: number) => t * t * (3 - 2 * t)

/** Altura (m) do grupo do carro. */
export const alturaDoCarro = (valor = curso.valor) => LIFT_H * suave(valor)

/** Leva a câmera e o alvo dela junto com o carro, que subiu dy; a câmera não atravessa o piso. */
export function seguirCarro(camera: { y: number }, alvo: { y: number }, dy: number) {
  alvo.y += dy
  camera.y = Math.max(CAMERA_Y_MIN, camera.y + dy)
}
