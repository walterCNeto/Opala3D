/** Estado do modo Funcionamento dos freios (força no pedal e falha de circuito) e o brilho do fluido. */
import { create } from 'zustand'
import { useBrilho, type Brilho } from './useBrilho'
import { CIRCUITOS, PRESSAO_MAXIMA, corDoFluido, estadoDosFreios, pecasDoFluido, type Falha } from './freios'

type Estado = {
  /** 0 a 1 da força máxima no pedal */
  controle: number
  falha: Falha
  setControle: (v: number) => void
  setFalha: (f: Falha) => void
}

export const useFreios = create<Estado>((set) => ({
  controle: 0,
  falha: null,
  setControle: (v) => set({ controle: Math.min(1, Math.max(0, v)) }),
  setFalha: (falha) => set({ falha }),
}))

let chave = ''
/** Acende as linhas e os pistões na cor da pressão enquanto o painel está aberto (`ativo`). */
export function destacarFluido(ativo: boolean) {
  const { controle, falha } = useFreios.getState()
  const nova = ativo ? `${controle.toFixed(2)}:${falha}` : ''
  if (nova === chave) return
  chave = nova
  const alvos = new Map<string, Brilho>(useBrilho.getState().alvos)
  const estado = estadoDosFreios(controle, falha)
  for (const c of CIRCUITOS) {
    const p = estado.pressao[c]
    const brilho = { cor: corDoFluido(p, falha === c), forca: 0.35 + (0.55 * p) / PRESSAO_MAXIMA }
    for (const id of pecasDoFluido(c)) {
      if (ativo) alvos.set(id, brilho)
      else alvos.delete(id)
    }
  }
  useBrilho.setState({ alvos })
}
