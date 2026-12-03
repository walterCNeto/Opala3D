/**
 * Regras do quiz: funções puras. A unidade de resposta é o "alvo": uma peça, ou o par _e/_d dela.
 */
import type { Peca } from './data'
import { ehMovelInterna } from './motor'

export type Alvo = {
  chave: string
  /** nome sem o lado */
  nome: string
  ids: string[]
  sistema: string
  interna: boolean
  estimado: boolean
  refs: string[]
}

export type Quantidade = 10 | 20 | 'todas'
export type Filtros = { sistemas: string[]; internas: boolean; estimadas: boolean; quantidade: Quantidade }
export type Tipo = 'identificar' | 'localizar'
export type Pergunta = { chave: string; tipo: Tipo }
export type Marca = { acertos: number; total: number; ms: number }
export type Sorte = () => number

export const chaveDe = (id: string) => id.replace(/_[ed]$/, '')
/** Tira o "E"/"D" do nome, no fim ou antes de um complemento entre parênteses. */
export const nomeSemLado = (nome: string) => nome.replace(/ [ED](?=$| \()/, '')

export function alvos(pecas: Peca[]): Alvo[] {
  const porChave = new Map<string, Alvo>()
  for (const p of pecas) {
    const chave = chaveDe(p.id)
    const a = porChave.get(chave)
    if (a) a.ids.push(p.id)
    else
      porChave.set(chave, {
        chave,
        nome: nomeSemLado(p.nome),
        ids: [p.id],
        sistema: p.sistema,
        interna: ehMovelInterna(p),
        estimado: !!p.estimado,
        refs: p.itens_ref ?? [],
      })
  }
  return [...porChave.values()]
}

export const filtrarAlvos = (todos: Alvo[], f: Filtros) =>
  todos.filter((a) => f.sistemas.includes(a.sistema) && (f.internas || !a.interna) && (f.estimadas || !a.estimado))

export function embaralhar<T>(lista: readonly T[], sorte: Sorte = Math.random): T[] {
  const out = [...lista]
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(sorte() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

/** Sorteia sem repetir alvo; metade das perguntas de cada tipo, em ordem aleatória. */
export function sortear(pool: Alvo[], quantidade: Quantidade, sorte: Sorte = Math.random): Pergunta[] {
  const escolhidos = embaralhar(pool, sorte).slice(0, quantidade === 'todas' ? pool.length : quantidade)
  const primeiro = sorte() < 0.5 ? 0 : 1
  const tipos = embaralhar(
    escolhidos.map((_, i): Tipo => ((i + primeiro) % 2 ? 'localizar' : 'identificar')),
    sorte,
  )
  return escolhidos.map((a, i) => ({ chave: a.chave, tipo: tipos[i] }))
}

/** Até n alvos errados, de nomes diferentes: os do mesmo sistema primeiro, os outros para completar. */
export function distratores(certo: Alvo, todos: Alvo[], sorte: Sorte = Math.random, n = 3): Alvo[] {
  const outros = embaralhar(
    todos.filter((a) => a.chave !== certo.chave),
    sorte,
  )
  const nomes = new Set([certo.nome])
  const out: Alvo[] = []
  for (const a of [...outros.filter((a) => a.sistema === certo.sistema), ...outros.filter((a) => a.sistema !== certo.sistema)]) {
    if (out.length === n) break
    if (nomes.has(a.nome)) continue
    nomes.add(a.nome)
    out.push(a)
  }
  return out
}

/** Chaves das 4 opções, em ordem aleatória. */
export const opcoesDe = (certo: Alvo, todos: Alvo[], sorte: Sorte = Math.random) =>
  embaralhar([certo, ...distratores(certo, todos, sorte)], sorte).map((a) => a.chave)

/** Vale a peça ou o par _e/_d dela. */
export const acertou = (chave: string, id: string) => chaveDe(id) === chave

export function placar(resultados: boolean[]) {
  const acertos = resultados.filter(Boolean).length
  const total = resultados.length
  return { acertos, total, percentual: total ? Math.round((100 * acertos) / total) : 0 }
}

export function formatarTempo(ms: number) {
  const s = Math.round(ms / 1000)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export const chaveFiltros = (f: Filtros) =>
  `opala3d.quiz:${[...f.sistemas].sort().join(',')}|internas=${+f.internas}|estimadas=${+f.estimadas}|n=${f.quantidade}`

/** Mais acertos em proporção; no empate, menos tempo. */
export function melhorQue(a: Marca, b: Marca | null): boolean {
  if (!b) return true
  const dif = a.acertos * b.total - b.acertos * a.total
  return dif > 0 || (dif === 0 && a.ms < b.ms)
}

type Armazem = () => Pick<Storage, 'getItem' | 'setItem'>
// dentro do try: com o storage bloqueado, o simples acesso a localStorage já lança
const doNavegador: Armazem = () => localStorage

export function lerMelhor(chave: string, armazem = doNavegador): Marca | null {
  try {
    const m = JSON.parse(armazem().getItem(chave) ?? 'null') as Marca | null
    return m && [m.acertos, m.total, m.ms].every(Number.isFinite) && m.total > 0 ? m : null
  } catch {
    return null
  }
}

export function guardarMelhor(chave: string, marca: Marca, armazem = doNavegador) {
  try {
    armazem().setItem(chave, JSON.stringify(marca))
  } catch {
    // sem storage o quiz segue sem histórico
  }
}
