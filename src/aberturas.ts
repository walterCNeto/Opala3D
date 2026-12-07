/** Capô, tampa do porta-malas e portas da lataria própria: nodes filhos do monobloco no lataria.glb. */
import dados from '../data/aberturas.json'

export type Abertura = {
  id: string
  nome: string
  /** Eixo da dobradiça, que passa pela origem do node. */
  eixo: 'x' | 'y' | 'z'
  /** Giro com a abertura toda aberta. */
  graus: number
  /** Giro maior com o carro no chão, sem as colunas do elevador. */
  graus_chao?: number
  /** Ponto da dobradiça no carro (mm), nos painéis soltos: o painel gira em torno dele no eixo `eixo`. */
  pivo?: [number, number, number]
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

/** Quanto do limite de chão vale agora (0 = elevador ligado, 1 = carro no chão). Fora do React. */
export const chao = { valor: 0 }

const suave = (t: number) => t * t * (3 - 2 * t)

/** Giro (rad) na fração dada, com partida e chegada suaves; `noChao`: fração do limite de chão. */
export const anguloDe = (a: Abertura, fracao: number, noChao = 0) =>
  ((a.graus + ((a.graus_chao ?? a.graus) - a.graus) * suave(noChao)) * Math.PI * suave(fracao)) / 180

/** true enquanto alguma porta aberta ainda passa do limite do elevador: ele espera para subir. */
export const portaNoCaminho = (abertas: Record<string, boolean>, noChao: number) =>
  noChao > 0 && aberturas.some((a) => a.graus_chao !== undefined && abertas[a.id])
