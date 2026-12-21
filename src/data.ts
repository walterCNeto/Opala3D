import partsJson from '../data/parts.json'
import catalogoJson from '../data/catalogo_pecas.json'

export type Geo = {
  tipo: 'box' | 'cyl' | 'sphere'
  dim?: [number, number, number]
  r?: number
  h?: number
  pos: [number, number, number]
  rot?: [number, number, number]
  /** Caixa local (mm) da malha quando ela passa muito da forma acima; centro relativo a pos. */
  envelope?: { dim: [number, number, number]; centro?: [number, number, number] }
}

export type PecaRaw = {
  id: string
  nome: string
  geo: Geo
  espelhar?: boolean
  ref_fig?: string
  codigo_gm?: string
  /** Números de peça do catálogo GM (tools/ligar_pn_gm.py); pn_gm_d quando o lado direito tem outro. */
  pn_gm?: string[]
  pn_gm_d?: string[]
  funcao?: string
  torque_nm?: number
  manutencao?: string
  glb?: string
  /** Malha própria (versionada) que substitui `glb` quando a carroceria escolhida é a "própria". */
  glb_proprio?: string
  /** "node": o node do glb já traz posição, rotação e escala finais (não encaixar na bbox de geo). */
  glb_transform?: 'node'
  /** Nome da malha paramétrica quando várias peças compartilham a mesma. */
  malha?: string
  /** Cópias da mesma malha numa peça só (posição em mm relativa a geo.pos); o glb tem um filho por cópia. */
  instancias?: Instancia[]
  /** Itens do catálogo que a peça representa, como "fig:item"; a "_d" herda os da "_e". */
  itens_ref?: string[]
  /** Forma estimada: o manual não tem figura numerada da peça. */
  estimado?: boolean
  /** Fixadores da peça; a "_d" herda os da "_e", espelhados. */
  pontos_fixacao?: PontoFixacao[]
  /** Bocais de conexão de fluido (mangueiras e tubos); a "_d" herda os da "_e", espelhados. */
  bocais?: Bocal[]
  /** Painel da carroceria (lote 17): espessura estimada da chapa, em mm. */
  espessura_mm?: number
  /** Como o painel se prende: "soldado" não sai sem cortar o ponto de solda. */
  junta?: 'soldado' | 'aparafusado' | 'articulado'
  /** Abertura (aberturas.json) que leva o painel junto; a "_d" usa a "_d". */
  abertura?: string
  /** Número do item na figura do catálogo, que a vista explodida mostra. */
  rotulo?: string
  /** Vista explodida da carroceria: deslocamento do painel em mm (o da "_d" é o espelho). */
  explode?: [number, number, number]
  /** Seção do catálogo a que o painel pertence. */
  secao_gm?: string
  /** Etapa do Desmontar da carroceria (1 = portas, capô e tampa … 4 = assoalho e estrutura); a "_d" herda a da "_e". */
  etapa?: number
  /** Peça gerada no navegador (src/acabamento.ts): chave em data/acabamento.json; a "_d" é o espelho exato da "_e". */
  forma?: string
  /**
   * Painel da carroceria a que a peça está presa (lote 19): na vista explodida e no Desmontar a peça anda com ele. A "_d" usa o
   * painel "_d" quando o dado termina em "_e"; o `explode` e a `etapa` do painel passam para a peça (herdarDoHospedeiro).
   */
  hospedeiro?: string
}

/** Tipos que a biblioteca procedural de src/fixadores.ts sabe modelar. */
export const TIPOS_FIXADOR = ['parafuso_sextavado', 'parafuso_flangeado', 'porca', 'porca_trava', 'arruela_lisa', 'arruela_pressao', 'prisioneiro', 'presilha'] as const
export type TipoFixador = (typeof TIPOS_FIXADOR)[number]

/**
 * Onde há um fixador (tools/lote16b.py). pos: mm, relativa a geo.pos e nos eixos do carro; normal: unitária,
 * para fora da peça (a cabeça, ou a ponta livre do prisioneiro, fica desse lado). A medida é do próprio ponto:
 * o build público não tem a transcrição do catálogo.
 */
export type PontoFixacao = {
  pos: [number, number, number]
  normal: [number, number, number]
  tipo: TipoFixador
  /** "M8" (métrico ISO) ou "3/8" (polegada UNC/UNF). */
  rosca: string
  /** Fios por polegada (polegada) ou passo em mm (métrico), quando o catálogo o diz. */
  passo?: number
  /** mm; só parafuso e prisioneiro. */
  comprimento?: number
  /** Números GM do item do catálogo (alternativos entre si: o mesmo item com mais de um número). */
  pns?: string[]
  /** A medida não saiu da extração do catálogo. */
  estimado?: boolean
  /** Padrão: zincado. */
  acabamento?: 'zincado' | 'fosfatizado'
}

/**
 * Bocal de conexão de fluido (tools/gerar_bocais.py): a boca de uma espiga, rosca ou flange. pos: mm, no referencial local da
 * peça (o do STL: origem em geo.pos, antes de geo.rot); dir: unitária, para fora da peça; d: diâmetro externo. A "_d" é o
 * espelho em z da "_e".
 */
export type Bocal = {
  id: string
  pos: [number, number, number]
  dir: [number, number, number]
  d: number
  tipo: 'espiga' | 'rosca' | 'flange'
}

export type Instancia = { pos: [number, number, number]; cil: number; valvula: 'adm' | 'esc' | 'vela' }

export type Peca = PecaRaw & { sistema: string; sistemaNome: string }

export type ItemFigura = {
  item: number
  nome: string
  id: string
  classe: 'peca' | 'fixador_vedacao'
  revisar?: boolean
}
export type Figura = {
  fig: string
  titulo: string
  sistema: string
  itens: ItemFigura[]
  itens_faltando?: number[]
}
export type Sistema = { id: string; nome: string }

type PartsFile = { sistemas: { id: string; nome: string; pecas: PecaRaw[] }[] }
type CatalogoFile = { figuras: Figura[] }

const espelharBocal = (b: Bocal): Bocal => ({ ...b, pos: [b.pos[0], b.pos[1], -b.pos[2]], dir: [b.dir[0], b.dir[1], -b.dir[2]] })

const espelharPonto = (q: PontoFixacao): PontoFixacao => ({
  ...q,
  pos: [q.pos[0], q.pos[1], -q.pos[2]],
  normal: [q.normal[0], q.normal[1], -q.normal[2]],
})

/**
 * Espelha as peças "_e" (espelhar !== false): cria "_d" com z invertido (rotações x e y negadas)
 * e nome com "E" final → "D". Com glb_transform "node", o glb já traz o node "_d" espelhado.
 */
export function expandirEspelhos(pecas: Peca[]): Peca[] {
  const out: Peca[] = []
  for (const p of pecas) {
    out.push(p)
    if (p.espelhar !== false && p.id.endsWith('_e')) {
      const id = p.id.slice(0, -2) + '_d'
      const { pos, rot } = p.geo
      out.push({
        ...p,
        id,
        nome: p.nome.replace(/E$/, 'D'),
        ...(p.abertura?.endsWith('_e') && { abertura: `${p.abertura.slice(0, -2)}_d` }),
        ...(p.hospedeiro?.endsWith('_e') && { hospedeiro: `${p.hospedeiro.slice(0, -2)}_d` }),
        ...(p.pn_gm_d && { pn_gm: p.pn_gm_d }),
        ...(p.pontos_fixacao && { pontos_fixacao: p.pontos_fixacao.map(espelharPonto) }),
        ...(p.bocais && { bocais: p.bocais.map(espelharBocal) }),
        geo: { ...p.geo, pos: [pos[0], pos[1], -pos[2]], ...(rot && { rot: [-rot[0], -rot[1], rot[2]] }) },
        ...(p.glb_transform === 'node' && { glb: `${p.glb!.split('#')[0]}#${id}` }),
        ...(p.glb_proprio && { glb_proprio: `${p.glb_proprio.split('#')[0]}#${id}` }),
      })
    }
  }
  return out
}

/** Peças presas a um painel (campo hospedeiro) herdam dele a etapa do Desmontar e o caminho da vista explodida (o "_d" já vem espelhado), a menos que a peça traga o seu `explode` (o forro da porta vai menos longe que a estrutura, para não cruzar o vão da porta). */
export function herdarDoHospedeiro(lista: Peca[]): Peca[] {
  const porId = new Map(lista.map((p) => [p.id, p]))
  return lista.map((p) => {
    const h = p.hospedeiro ? porId.get(p.hospedeiro) : undefined
    if (!h) return p
    const e = h.explode
    return {
      ...p,
      ...(h.etapa && { etapa: h.etapa }),
      ...(e && !p.explode && { explode: (h.id.endsWith('_d') ? [e[0], e[1], -e[2]] : e) as [number, number, number] }),
    }
  })
}

export function achatar(parts: PartsFile): Peca[] {
  return parts.sistemas.flatMap((s) =>
    s.pecas.map((p) => ({ ...p, sistema: s.id, sistemaNome: s.nome })),
  )
}

const num = (v: unknown) => typeof v === 'number' && Number.isFinite(v)
const pos3 = (v: unknown) => Array.isArray(v) && v.length === 3 && v.every(num)
const positivo = (v: unknown) => num(v) && (v as number) > 0

export const chaveItem = (fig: string, item: number) => `${fig}:${item}`

/** Item do catálogo apontado por um "fig:item"; undefined se não existe. */
export function itemDoCatalogo(ref: string, figs: Figura[]) {
  const [fig] = ref.split(':')
  const achado = figs.find((f) => f.fig === fig)?.itens.find((i) => chaveItem(fig, i.item) === ref)
  return achado && { fig, item: achado.item, nome: achado.nome }
}

/** Índice reverso de itens_ref: "fig:item" → ids das peças (já expandidas, "_e" antes de "_d"). */
export function indiceReverso(pecas: Peca[]): Map<string, string[]> {
  const indice = new Map<string, string[]>()
  for (const p of pecas)
    for (const ref of p.itens_ref ?? []) {
      const ids = indice.get(ref)
      if (ids) ids.push(p.id)
      else indice.set(ref, [p.id])
    }
  return indice
}

/** Devolve a lista de problemas de uma geo (vazia = válida). */
export function problemasGeo(g: Geo | undefined): string[] {
  if (!g) return ['geo ausente']
  const e: string[] = []
  if (!pos3(g.pos)) e.push('pos inválida')
  if (g.rot !== undefined && !pos3(g.rot)) e.push('rot inválida')
  if (g.tipo === 'box') {
    if (!(pos3(g.dim) && g.dim!.every(positivo))) e.push('dim inválida')
  } else if (g.tipo === 'cyl') {
    if (!positivo(g.r) || !positivo(g.h)) e.push('r/h inválidos')
  } else if (g.tipo === 'sphere') {
    if (!positivo(g.r)) e.push('r inválido')
  } else e.push(`tipo desconhecido: ${String((g as Geo).tipo)}`)
  return e
}

/** Problemas dos pontos de fixação de uma peça (vazia = válidos). */
export function problemasFixadores(p: Peca): string[] {
  const e: string[] = []
  p.pontos_fixacao?.forEach((q, i) => {
    const nome = `${p.id}.pontos_fixacao[${i}]`
    if (!(TIPOS_FIXADOR as readonly string[]).includes(q.tipo)) e.push(`${nome}: tipo desconhecido ${String(q.tipo)}`)
    if (!pos3(q.pos)) e.push(`${nome}: pos inválida`)
    if (!pos3(q.normal) || Math.abs(Math.hypot(...q.normal) - 1) > 0.01) e.push(`${nome}: normal inválida`)
    if (typeof q.rosca !== 'string' || !/^(M\d+(\.\d+)?|\d+\/\d+)$/.test(q.rosca)) e.push(`${nome}: rosca inválida ${String(q.rosca)}`)
    const comprido = q.tipo === 'parafuso_sextavado' || q.tipo === 'parafuso_flangeado' || q.tipo === 'prisioneiro'
    if (comprido !== (q.comprimento !== undefined) || (q.comprimento !== undefined && !positivo(q.comprimento))) e.push(`${nome}: comprimento ${comprido ? 'obrigatório' : 'só para parafuso e prisioneiro'}`)
    if (q.pns && !(Array.isArray(q.pns) && q.pns.every((n) => /^[0-9A-Z]{8}$/.test(n)))) e.push(`${nome}: pns inválidos`)
  })
  return e
}

export function validar(parts: PartsFile, cat: CatalogoFile) {
  const erros: string[] = []
  const avisos: string[] = []
  const pecas = herdarDoHospedeiro(expandirEspelhos(achatar(parts)))
  const ids = new Set<string>()
  for (const p of pecas) {
    if (ids.has(p.id)) erros.push(`id duplicado: ${p.id}`)
    ids.add(p.id)
    for (const m of problemasGeo(p.geo)) erros.push(`${p.id}: ${m}`)
  }
  for (const p of pecas) erros.push(...problemasFixadores(p))
  for (const p of pecas) if (p.hospedeiro && !ids.has(p.hospedeiro)) erros.push(`${p.id}: hospedeiro ${p.hospedeiro} não existe`)
  for (const s of parts.sistemas) if (!s.pecas.length) erros.push(`sistema vazio: ${s.id}`)
  const figs = new Set(cat.figuras.map((f) => f.fig))
  for (const p of pecas)
    if (p.ref_fig && !figs.has(p.ref_fig)) avisos.push(`${p.id}: ref_fig ${p.ref_fig} não está no catálogo`)
  for (const p of pecas)
    for (const ref of p.itens_ref ?? [])
      if (!itemDoCatalogo(ref, cat.figuras)) avisos.push(`${p.id}: itens_ref ${ref} não está no catálogo`)
  return { erros, avisos, pecas }
}

const resultado = validar(partsJson as unknown as PartsFile, catalogoJson as unknown as CatalogoFile)
if (resultado.erros.length) throw new Error('parts.json inválido:\n' + resultado.erros.join('\n'))
for (const a of resultado.avisos) console.warn('[data]', a)

export const pecas: Peca[] = resultado.pecas
export const sistemas: Sistema[] = (partsJson as unknown as PartsFile).sistemas.map(({ id, nome }) => ({ id, nome }))
export const figuras: Figura[] = (catalogoJson as unknown as CatalogoFile).figuras
export const figuraPorId = new Map(figuras.map((f) => [f.fig, f]))
const pecasPorItem = indiceReverso(pecas)
/** Ids das peças 3D ligadas a um item do catálogo (vazio = item sem peça). */
export const pecasDoItem = (fig: string, item: number): string[] => pecasPorItem.get(chaveItem(fig, item)) ?? []
export const rawParts = partsJson as unknown as PartsFile
export const rawVeiculo = partsJson.veiculo
export const rawCatalogo = catalogoJson as unknown as CatalogoFile
