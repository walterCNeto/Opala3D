import configuracaoJson from '../data/configuracao.json'
import { existeModelo } from './modelos'

/** Uma linha do Catálogo Eletrônico GM (data/catalogo_gm.json, tools/importar_catalogo_gm.py). */
export type ItemGm = {
  secao: string
  pagina_pdf: number
  figura: number | null
  item: number | null
  ano_ini: number
  ano_fim: number
  modelos: string | null
  /** Todos os grupos são exigidos; dentro do grupo basta um código. */
  rpo_inclui: string[][]
  rpo_exclui: string[]
  corte: string[]
  aplicacao: string
  descricao: string
  pn: string | null
  pn_entre_parenteses: boolean
  qtd: number | string | null
  substituta: string | null
  nls: boolean
}
export type CatalogoGm = { fonte: string; opcoes: Record<string, string>; itens: ItemGm[] }
export type Configuracao = { ano: number; motor: string; cambio: string; opcionais: string[]; secoes_ausentes?: string[] }
export type Situacao = 'aplica' | 'verificar' | 'nao'

export const configuracao: Configuracao = configuracaoJson

export const codigosDoCarro = (c: Configuracao) => new Set([c.motor, c.cambio, ...c.opcionais])

const cor = (codigo: string) => /^\d+$/.test(codigo)

/** Cópia de situacao() de tools/catalogo_regras.py; os testes comparam as duas no catálogo inteiro. */
export function situacao(i: ItemGm, cfg: Configuracao = configuracao): Situacao {
  const [ini, fim] = [i.ano_ini, i.ano_fim].sort((a, b) => a - b)
  if (!(ini <= cfg.ano && cfg.ano <= fim) || cfg.secoes_ausentes?.includes(i.secao)) return 'nao'
  const carro = codigosDoCarro(cfg)
  let duvida = i.ano_ini > i.ano_fim // faixa invertida no próprio catálogo
  for (const g of i.rpo_inclui)
    if (!g.some((c) => carro.has(c))) {
      if (!g.every(cor)) return 'nao'
      duvida = true // cor do acabamento: a configuração não a informa
    }
  if (i.rpo_exclui.some((c) => carro.has(c))) return 'nao'
  duvida ||= i.rpo_exclui.some(cor)
  for (const c of i.corte) {
    // "a partir de" só é duvidoso se a faixa começa no ano do carro; "até", se termina nele
    const borda = /^AP?\/P|^AP\//.test(c.split(':').at(-1)!) ? i.ano_ini : i.ano_fim
    if (borda === cfg.ano) return 'verificar'
  }
  return duvida ? 'verificar' : 'aplica'
}

export const ehFixador = (i: ItemGm) => /^(PARAFUSO|PORCA|ARRUELA|PRESILHA)/.test(i.descricao)

export type Contagem = { ligados: number; total: number }
export type Cobertura = { pecas: Contagem; fixadores: Contagem; verificar: number }

/** Dos itens que aplicam ao carro, quantos têm o número numa peça 3D (pn_gm). */
export function cobertura(itens: ItemGm[], pecas: { pn_gm?: string[] }[], cfg: Configuracao = configuracao): Cobertura {
  const ligados = new Set(pecas.flatMap((p) => p.pn_gm ?? []))
  const r: Cobertura = { pecas: { ligados: 0, total: 0 }, fixadores: { ligados: 0, total: 0 }, verificar: 0 }
  for (const i of itens) {
    const s = situacao(i, cfg)
    if (s === 'verificar') r.verificar++
    if (s !== 'aplica') continue
    const c = ehFixador(i) ? r.fixadores : r.pecas
    c.total++
    if (i.pn && ligados.has(i.pn)) c.ligados++
  }
  return r
}

export const percentual = ({ ligados, total }: Contagem) =>
  `${(total ? (100 * ligados) / total : 0).toLocaleString('pt-BR', { minimumFractionDigits: 3, maximumFractionDigits: 3 })}%`

/** As linhas do catálogo que dão os números da peça e não estão descartadas para o carro; sem repetição. */
export function linhasDaPeca(itens: ItemGm[], pns: string[], cfg: Configuracao = configuracao) {
  const vistos = new Set<string>()
  return itens.flatMap((i) => {
    if (!i.pn || !pns.includes(i.pn)) return []
    const s = situacao(i, cfg)
    const chave = [i.pn, i.descricao, i.aplicacao, i.ano_ini, i.ano_fim, i.qtd, i.substituta].join('|')
    if (s === 'nao' || vistos.has(chave)) return []
    vistos.add(chave)
    return [{ ...i, situacao: s }]
  })
}

let consulta: Promise<CatalogoGm | null> | undefined

/**
 * O catálogo é material da GM: fica fora do git e do build público, e é lido em tempo de execução.
 * null = build público ou data/catalogo_gm.json ausente. HEAD antes do GET, como nas figuras.
 */
export function carregarCatalogoGm(): Promise<CatalogoGm | null> {
  const url = `${import.meta.env.BASE_URL}dados_gm/catalogo_gm.json`
  consulta ??= existeModelo(url)
    .then((existe) => (existe ? fetch(url).then((r) => r.json() as Promise<CatalogoGm>) : null))
    .catch(() => null)
  return consulta
}

/** O que o painel diz quando não há catálogo. */
export const avisoSemCatalogo = (publico: boolean) =>
  publico ? 'disponível na versão completa' : 'catálogo não gerado — rode python tools/importar_catalogo_gm.py'
