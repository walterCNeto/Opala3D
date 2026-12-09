/**
 * Acabamento externo (lote 18), interior (lote 19) mecânica (lote 20) e elétrica (lote 21): carrega, sob demanda, as formas (data/acabamento.json, data/interior.json e data/mecanica20.json) e as superfícies da lataria de que
 * elas dependem (data/acabamento_malhas.json), e constrói a geometria de cada peça (src/acabamento_geom.ts).
 */
import { useEffect, useState } from 'react'
import { construir, type Forma, type Malhas, type ParteGeo } from './acabamento_geom'

export type DadosAcabamento = { formas: Record<string, Forma>; malhas: Malhas }

let promessa: Promise<DadosAcabamento> | undefined
/** Um só download (dois chunks do bundle) para todas as peças. */
export function carregarAcabamento(): Promise<DadosAcabamento> {
  promessa ??= Promise.all([
    import('../data/acabamento.json'),
    import('../data/acabamento_malhas.json'),
    import('../data/interior.json'),
    import('../data/mecanica20.json'),
    import('../data/eletrica21.json'),
  ]).then(
    ([a, m, i, k, e]) => ({
      formas: {
        ...(a.default as unknown as { formas: Record<string, Forma> }).formas,
        ...(i.default as unknown as { formas: Record<string, Forma> }).formas,
        ...(k.default as unknown as { formas: Record<string, Forma> }).formas,
        ...(e.default as unknown as { formas: Record<string, Forma> }).formas,
      },
      malhas: m.default as unknown as Malhas,
    }),
  )
  return promessa
}

/** Dados do acabamento, ou null enquanto carregam. */
export function useDadosAcabamento(): DadosAcabamento | null {
  const [d, setD] = useState<DadosAcabamento | null>(null)
  useEffect(() => {
    let vivo = true
    void carregarAcabamento().then((x) => vivo && setD(x))
    return () => {
      vivo = false
    }
  }, [])
  return d
}

const cache = new Map<string, ParteGeo[]>()
/** Geometrias da peça (a "_d" é o espelho da "_e"); guardadas, já que várias peças e remontagens repetem a conta. */
export function geometriasDe(dados: DadosAcabamento, forma: string, espelho: boolean): ParteGeo[] {
  const chave = `${forma}|${espelho}`
  let g = cache.get(chave)
  if (!g) {
    const f = dados.formas[forma]
    if (!f) throw new Error(`forma desconhecida: ${forma}`)
    cache.set(chave, (g = construir(f, dados.malhas, espelho)))
  }
  return g
}
