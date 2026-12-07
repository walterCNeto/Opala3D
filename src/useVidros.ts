/**
 * Vidros das portas (lote 18): descem para dentro da porta pela máquina de vidro. O alvo vem do botão do painel da peça;
 * sem ele, a porta aberta (modo Abrir) baixa o vidro e a fechada o sobe.
 */
import { create } from 'zustand'

/** Nível atual do vidro de cada porta (0 em cima, 1 dentro da porta): quem anima é o AnimadorDoInterior; o vidro e a manivela só leem. */
export const niveisVidro: Record<string, number> = {}

/** Segundos que o vidro leva do alto ao fim do curso. */
export const DURACAO_VIDRO = 1.6

export const useVidros = create<{
  /** alvo escolhido no botão, por porta (id da abertura, "porta_diant_e"…); ausente = acompanha a porta */
  manual: Record<string, 0 | 1>
  alternar: (porta: string, aberta: boolean) => void
  soltar: () => void
}>((set) => ({
  manual: {},
  alternar: (porta, aberta) =>
    set((s) => {
      const atual = s.manual[porta] ?? (aberta ? 1 : 0)
      return { manual: { ...s.manual, [porta]: atual ? 0 : 1 } }
    }),
  soltar: () => set({ manual: {} }),
}))

/** Para onde o vidro da porta vai: 0 em cima, 1 todo dentro da porta. */
export const alvoDoVidro = (manual: Record<string, 0 | 1>, porta: string, aberta: boolean): 0 | 1 => manual[porta] ?? (aberta ? 1 : 0)

/** Anda `nivel` até `alvo` em DURACAO_VIDRO segundos. */
export function passoVidro(nivel: number, alvo: number, dt: number): number {
  const passo = dt / DURACAO_VIDRO
  return nivel < alvo ? Math.min(alvo, nivel + passo) : Math.max(alvo, nivel - passo)
}

/** O vidro (ou a máquina) de porta: id da peça → id da porta; undefined nas outras peças. */
export const portaDoVidro = (id: string): string | undefined => {
  const m = /^(?:vidro_porta|regulador_vidro)_(diant|tras)_([ed])$/.exec(id)
  return m ? `porta_${m[1]}_${m[2]}` : undefined
}
