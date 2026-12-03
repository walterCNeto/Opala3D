/** Capô, tampa do porta-malas e portas da lataria própria: nodes filhos do monobloco no lataria.glb. */
import dados from '../data/aberturas.json'

export type Abertura = {
  id: string
  nome: string
  /** Eixo da dobradiça, que passa pela origem do node. */
  eixo: 'x' | 'y' | 'z'
  /** Giro com a abertura toda aberta. */
  graus: number
}

export const aberturas = dados as Abertura[]
export const aberturaPorId = new Map(aberturas.map((a) => [a.id, a]))
export const DICA_SEM_ABERTURAS = 'disponível na lataria própria'
export const DURACAO_ABERTURA = 0.6 // s

/** Avança a fração aberta (0–1) rumo ao alvo, dt segundos de cada vez. */
export function passoAbertura(atual: number, aberta: boolean, dt: number): number {
  const passo = dt / DURACAO_ABERTURA
  return aberta ? Math.min(1, atual + passo) : Math.max(0, atual - passo)
}

/** Giro (rad) na fração dada, com partida e chegada suaves. */
export const anguloDe = (a: Abertura, fracao: number) => (a.graus * Math.PI * fracao * fracao * (3 - 2 * fracao)) / 180
