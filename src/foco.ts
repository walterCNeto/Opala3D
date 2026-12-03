import { DURACAO_PULSO } from './enquadrar'

/** Opacidade das peças fora de foco. */
export const OPACIDADE_ESMAECIDA = 0.08
const DURACAO_TRANSICAO = 0.3 // s

/**
 * Peças em foco: as isoladas ou as destacadas, durante o pulso e depois dele até a câmera se mexer
 * (`solto`). null = não há foco.
 */
export function idsEmFoco(
  isolado: string[] | null,
  destaque: { ids: string[]; inicio: number } | null,
  agora: number,
  solto: boolean,
): string[] | null {
  if (isolado) return isolado
  if (!destaque) return null
  return !solto || (agora - destaque.inicio) / 1000 < DURACAO_PULSO ? destaque.ids : null
}

/** Aproxima a opacidade do alvo em ritmo constante, dt segundos de cada vez. */
export function passoFoco(atual: number, alvo: number, dt: number): number {
  const passo = ((1 - OPACIDADE_ESMAECIDA) * dt) / DURACAO_TRANSICAO
  return alvo > atual ? Math.min(alvo, atual + passo) : Math.max(alvo, atual - passo)
}
