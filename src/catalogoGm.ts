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
  /** De tools/classificar_itens.py; só os itens que aplicam ao carro a têm. */
  classe?: Classe | null
  /** Cortes de chassi já decididos para o carro (só o resultado, nunca o número do chassi). */
  corte_chassi?: Record<string, boolean>
}
export type Classe = 'modelavel' | 'consumivel_kit' | 'duplicado'
export type CatalogoGm = { fonte: string; opcoes: Record<string, string>; itens: ItemGm[] }
export type Configuracao = {
  ano: number
  motor: string
  cambio: string
  opcionais: string[]
  secoes_ausentes?: string[]
  /** Série do código de modelo (chassi 9BGVR69F…: R) e carroceria: 69 = sedã 4 portas. */
  serie?: string
  /** Carroceria do código de modelo: 69 = sedã 4 portas. */
  modelo?: string
  cor?: string
  /** O que se publica do número do motor: ele é maior que este. */
  motor_posterior_a?: string
  /** Só de data/configuracao_privada.json (fora do git), lido pelas ferramentas e testes; o app não o leva. */
  motor_numero?: string
  /** Os 6 últimos dígitos do chassi; só dos testes (o app lê o resultado gravado em corte_chassi). */
  chassi_sequencial?: number
}
export type Situacao = 'aplica' | 'verificar' | 'nao'

export const configuracao: Configuracao = configuracaoJson

export const codigosDoCarro = (c: Configuracao) => new Set([c.motor, c.cambio, ...c.opcionais])

const cor = (codigo: string) => /^\d+$/.test(codigo)

// número de motor: série (9JC), sequência (3 dígitos) e sufixo, que não entra na comparação
const MOTOR = /^(\d[A-Z]{2})(\d{3})[A-Z]*$/
const CORTE_MOTOR = /^(?:(\d)cil:)?(AP|AS)\/M-(.*)$/
const CILINDROS: Record<string, number> = { L22: 6, L30: 6, LX7: 6, LW6: 4, LX5: 4, LX6: 4 }

/** Cópia de corte_de_motor() de tools/catalogo_regras.py: null = não dá para decidir. */
export function corteDeMotor(corte: string, cfg: Configuracao): boolean | 'outro' | null {
  const m = CORTE_MOTOR.exec(corte)
  if (!m) return null
  if (m[1] && Number(m[1]) !== CILINDROS[cfg.motor]) return 'outro'
  const alvo = MOTOR.exec(m[3])
  const exato = MOTOR.exec(cfg.motor_numero ?? '')
  const minimo = exato ?? MOTOR.exec(cfg.motor_posterior_a ?? '')
  if (!alvo || !minimo || alvo[1] !== minimo[1]) return null
  const c = Number(alvo[2])
  // sem o número exato só se sabe que ele é maior que o de motor_posterior_a
  const menor = Number(minimo[2]) + (exato ? 0 : 1)
  const maior = exato ? Number(exato[2]) : Infinity
  if (m[2] === 'AP') return menor >= c ? true : maior < c ? false : null // a partir de
  return maior <= c ? true : menor > c ? false : null // até
}

const CORTE_CHASSI = /^(?:(\d)cil:)?A\/([PS])-(\d{5,6})\.?$/

/**
 * Cópia de corte_de_chassi() de tools/catalogo_regras.py: só decide o corte claramente do ano do carro. O de 5
 * dígitos perdeu um zero na impressão do catálogo: vale como n e como n*10, e só decide quando as duas leituras
 * concordam. Sem o sequencial (o app), usa o resultado gravado no item.
 */
export function corteDeChassi(corte: string, i: ItemGm, cfg: Configuracao): boolean | 'outro' | null {
  const m = CORTE_CHASSI.exec(corte)
  if (!m) return null
  if (m[1] && Number(m[1]) !== CILINDROS[cfg.motor]) return 'outro'
  const aPartir = m[2] === 'P'
  if (i.ano_ini > i.ano_fim || (aPartir ? i.ano_ini : i.ano_fim) !== cfg.ano) return null
  if (cfg.chassi_sequencial === undefined) return i.corte_chassi?.[corte] ?? null
  const seq = cfg.chassi_sequencial
  const n = Number(m[3])
  const leituras = (m[3].length === 6 ? [n] : [n, n * 10]).map((c) => (aPartir ? seq >= c : seq <= c))
  return leituras.every((r) => r === leituras[0]) ? leituras[0] : null
}

/** Cópia de situacao() de tools/catalogo_regras.py; os testes comparam as duas no catálogo inteiro. */
export function situacao(i: ItemGm, cfg: Configuracao = configuracao): Situacao {
  const [ini, fim] = [i.ano_ini, i.ano_fim].sort((a, b) => a - b)
  if (!(ini <= cfg.ano && cfg.ano <= fim) || cfg.secoes_ausentes?.includes(i.secao)) return 'nao'
  // modelos "NPQR15/69": os números são as carrocerias; sem número, serve a todas
  const carrocerias: string[] = i.modelos?.match(/\d\d/g) ?? []
  if (cfg.modelo && carrocerias.length && !carrocerias.includes(cfg.modelo)) return 'nao'
  // série do código de modelo ("NPQR15/69/87"): as letras são as séries; sem letras, serve a todas
  const series = /^[A-Z]*/.exec(i.modelos ?? '')![0]
  if (cfg.serie && series && !series.includes(cfg.serie)) return 'nao'
  const carro = codigosDoCarro(cfg)
  let duvida = i.ano_ini > i.ano_fim // faixa invertida no próprio catálogo
  for (const g of i.rpo_inclui)
    if (!g.some((c) => carro.has(c))) {
      if (!g.every(cor)) return 'nao'
      duvida = true // cor do acabamento: a configuração não a informa
    }
  if (i.rpo_exclui.some((c) => carro.has(c))) return 'nao'
  duvida ||= i.rpo_exclui.some(cor)
  let naBorda = false
  for (const c of i.corte) {
    const motor = corteDeMotor(c, cfg)
    if (motor === false) return 'nao'
    if (motor !== null) continue // decidido, ou de outro motor
    const chassi = corteDeChassi(c, i, cfg)
    if (chassi === false) return 'nao'
    if (chassi !== null) continue
    // "a partir de" só é duvidoso se a faixa começa no ano do carro; "até", se termina nele
    const borda = /^AP?\/P|^AP\//.test(c.split(':').at(-1)!) ? i.ano_ini : i.ano_fim
    naBorda ||= borda === cfg.ano
  }
  return duvida || naBorda ? 'verificar' : 'aplica'
}

export const ehFixador = (i: ItemGm) => /^(PARAFUSO|PORCA|ARRUELA|PRESILHA)/.test(i.descricao)

export type Contagem = { ligados: number; total: number }
export type Cobertura = {
  pecas: Contagem
  fixadores: Contagem
  /** Itens que aplicam ao carro, por classe; só os modeláveis entram no denominador. */
  classes: Record<Classe, number>
  verificar: number
}

/**
 * Dos itens que aplicam ao carro e são modeláveis (não kits/consumíveis nem repetidos), quantos têm o número numa
 * peça 3D (pn_gm) ou, nos fixadores, num ponto de fixação instanciado (pontos_fixacao). Catálogo sem classe (tools/classificar_itens.py não rodou): todos contam como modeláveis.
 */
export function cobertura(
  itens: ItemGm[],
  pecas: { pn_gm?: string[]; pontos_fixacao?: { pns?: string[] }[] }[],
  cfg: Configuracao = configuracao,
  /** tubos, mangueiras, cabos e chicote (data/linhas.json): o número da linha e o das presilhas instanciadas nela contam */
  linhas: { pn_gm?: string[]; presilhas?: { pns?: string[] }[]; terminais?: { pns?: string[] }[] }[] = [],
): Cobertura {
  // as abraçadeiras das pontas são peças no catálogo (não começam por PARAFUSO/PORCA)
  const nasPontas = linhas.flatMap((l) => l.terminais?.flatMap((t) => t.pns ?? []) ?? [])
  const ligados = new Set([...pecas.flatMap((p) => p.pn_gm ?? []), ...linhas.flatMap((l) => l.pn_gm ?? []), ...nasPontas])
  // um fixador está coberto quando o item do catálogo tem ao menos um ponto instanciado (pontos_fixacao ou presilha de linha)
  const instanciados = new Set([
    ...pecas.flatMap((p) => p.pontos_fixacao?.flatMap((q) => q.pns ?? []) ?? []),
    ...linhas.flatMap((l) => l.presilhas?.flatMap((q) => q.pns ?? []) ?? []),
  ])
  const r: Cobertura = { pecas: { ligados: 0, total: 0 }, fixadores: { ligados: 0, total: 0 }, classes: { modelavel: 0, consumivel_kit: 0, duplicado: 0 }, verificar: 0 }
  for (const i of itens) {
    const s = situacao(i, cfg)
    if (s === 'verificar') r.verificar++
    if (s !== 'aplica') continue
    const classe = i.classe ?? 'modelavel'
    r.classes[classe]++
    if (classe !== 'modelavel') continue
    const c = ehFixador(i) ? r.fixadores : r.pecas
    c.total++
    if (i.pn && (ehFixador(i) ? instanciados : ligados).has(i.pn)) c.ligados++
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
