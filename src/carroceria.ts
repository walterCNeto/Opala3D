import { pecas, type Peca } from './data'

/** "escaneada": carroceria.glb, só na versão local. "propria": lataria.glb, gerada por script. */
export type Carroceria = 'escaneada' | 'propria'

/**
 * A carroceria a mostrar. Sem escolha, a escaneada quando o arquivo existe; undefined enquanto não
 * se sabe se existe.
 */
export function carroceriaAtual(escolha: Carroceria | null, temEscaneada: boolean | undefined): Carroceria | undefined {
  if (temEscaneada === undefined) return escolha === 'propria' ? 'propria' : undefined
  if (!temEscaneada) return 'propria'
  return escolha ?? 'escaneada'
}

/**
 * Na lataria própria a carroceria é a em painéis (sistema "carroceria"): o monobloco inteiro sai e os painéis entram.
 * Na escaneada, que é de malha única, os painéis não existem.
 */
export const escondidaPorCarroceria = (p: Pick<Peca, 'id' | 'sistema'>, atual: Carroceria | undefined): boolean =>
  p.sistema === 'carroceria' || p.sistema === 'acabamento' || p.sistema === 'interior' ? atual !== 'propria' : p.id === 'monobloco' && atual === 'propria'

/**
 * A peça com o glb da carroceria escolhida; as que não têm malha própria saem como entraram.
 * Enquanto não há decisão, fica sem glb (placeholder).
 */
export function comCarroceria(p: Peca, atual: Carroceria | undefined): Peca {
  // o acabamento procedural (lotes 18 e 19) só vale na lataria própria; nas outras, as luminárias voltam ao glb
  if (p.forma && p.glb && atual !== 'propria') return { ...p, forma: undefined }
  if (!p.glb_proprio || atual === 'escaneada') return p
  return { ...p, glb: atual && p.glb_proprio }
}

/** Sistemas cujas peças são, todas, carroceria: a lataria em painéis e o acabamento externo (vidros, borrachas, frisos, grade, para-choques, emblemas). */
const SISTEMAS_DE_CARROCERIA = new Set(['carroceria', 'acabamento'])

/**
 * Peças de carroceria, de qualquer sistema: o monobloco (escaneado ou próprio), os sistemas de carroceria e
 * toda peça presa a uma delas (faróis e lanternas, que são do sistema elétrico). O interior fica de fora:
 * as forrações são presas a painéis, mas aparecem com a carroceria escondida.
 */
export const PECAS_DE_CARROCERIA: ReadonlySet<string> = (() => {
  const ids = new Set(pecas.filter((p) => p.id === 'monobloco' || SISTEMAS_DE_CARROCERIA.has(p.sistema)).map((p) => p.id))
  for (let mudou = true; mudou; ) {
    mudou = false
    for (const p of pecas)
      if (!ids.has(p.id) && p.sistema !== 'interior' && p.hospedeiro && ids.has(p.hospedeiro)) {
        ids.add(p.id)
        mudou = true
      }
  }
  return ids
})()

export const ehCarroceria = (p: Pick<Peca, 'id'>): boolean => PECAS_DE_CARROCERIA.has(p.id)

/**
 * A peça está à vista pelos filtros de sistema? A carroceria (e o que se prende a ela) só aparece com o
 * filtro "carroceria" ligado, nos dois modos; o monobloco depende só dele, o resto também do próprio sistema.
 */
export const visivelPeloSistema = (p: Pick<Peca, 'id' | 'sistema'>, visiveis: Record<string, boolean>): boolean =>
  ehCarroceria(p) ? !!visiveis.carroceria && (p.id === 'monobloco' || !!visiveis[p.sistema]) : !!visiveis[p.sistema]

/** Liga os filtros que a peça precisa para aparecer (o sistema dela e, se for carroceria, a carroceria). */
export function mostrarPeca(visiveis: Record<string, boolean>, p: Pick<Peca, 'id' | 'sistema'>): void {
  visiveis[p.sistema] = true
  if (ehCarroceria(p)) visiveis.carroceria = true
}
