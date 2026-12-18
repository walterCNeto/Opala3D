/**
 * Vidros elétricos das portas (opcional T18): o motor da porta move a máquina e o vidro desce para dentro da porta.
 * Quem manda são os interruptores do console, e só há corrente com a chave em ignição e o disjuntor térmico fechado
 * (circuito N). Sem corrente o vidro para onde está.
 */
import { create } from 'zustand'

/** Nível atual do vidro de cada porta (0 em cima, 1 dentro da porta): quem anima é o AnimadorDoInterior; o vidro só lê. */
export const niveisVidro: Record<string, number> = {}

/** Segundos que o vidro leva do alto ao fim do curso. */
export const DURACAO_VIDRO = 1.6

/** Para onde cada vidro vai, por porta (id da abertura, "porta_diant_e"…): 0 em cima, 1 embaixo; ausente = em cima. */
export type Alvos = Record<string, number>

export const useVidros = create<{
  alvo: Alvos
  /** aperta o interruptor da porta: inverte o sentido; sem corrente nada acontece */
  alternar: (porta: string, corrente: boolean) => void
  soltar: () => void
}>((set) => ({
  alvo: {},
  alternar: (porta, corrente) =>
    set((s) => (corrente ? { alvo: { ...s.alvo, [porta]: alvoDoVidro(s.alvo, porta) > 0.5 ? 0 : 1 } } : s)),
  soltar: () => set({ alvo: {} }),
}))

export const alvoDoVidro = (alvo: Alvos, porta: string): number => alvo[porta] ?? 0

/** Anda `nivel` até `alvo` em DURACAO_VIDRO segundos; sem corrente, fica onde está. */
export function passoVidro(nivel: number, alvo: number, dt: number, corrente = true): number {
  if (!corrente) return nivel
  const passo = dt / DURACAO_VIDRO
  return nivel < alvo ? Math.min(alvo, nivel + passo) : Math.max(alvo, nivel - passo)
}

/** Posição da tecla do interruptor: 0 descendo, 1 subindo, 0,5 solta (também sem corrente). */
export const teclaDoVidro = (nivel: number, alvo: number, corrente: boolean) =>
  !corrente || nivel === alvo ? 0.5 : nivel < alvo ? 0 : 1

/** A porta do vidro elétrico (vidro, máquina, motor ou interruptor): id da peça → id da porta; undefined nas outras peças. */
export const portaDoVidro = (id: string): string | undefined => {
  const m = /^(?:vidro_porta|regulador_vidro|motor_vidro|interruptor_vidro)_(diant|tras)_([ed])$/.exec(id)
  return m ? `porta_${m[1]}_${m[2]}` : undefined
}
