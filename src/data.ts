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
        ...(p.pn_gm_d && { pn_gm: p.pn_gm_d }),
        geo: { ...p.geo, pos: [pos[0], pos[1], -pos[2]], ...(rot && { rot: [-rot[0], -rot[1], rot[2]] }) },
        ...(p.glb_transform === 'node' && { glb: `${p.glb!.split('#')[0]}#${id}` }),
        ...(p.glb_proprio && { glb_proprio: `${p.glb_proprio.split('#')[0]}#${id}` }),
      })
    }
  }
  return out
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

export function validar(parts: PartsFile, cat: CatalogoFile) {
  const erros: string[] = []
  const avisos: string[] = []
  const pecas = expandirEspelhos(achatar(parts))
  const ids = new Set<string>()
  for (const p of pecas) {
    if (ids.has(p.id)) erros.push(`id duplicado: ${p.id}`)
    ids.add(p.id)
    for (const m of problemasGeo(p.geo)) erros.push(`${p.id}: ${m}`)
  }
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
