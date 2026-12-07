import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO, type Node } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Matrix4, Quaternion, Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { aberturaPorId } from '../src/aberturas'
import { escondidaPorCarroceria } from '../src/carroceria'
import { situacao, type CatalogoGm } from '../src/catalogoGm'
import { pecas, rawParts } from '../src/data'
import { ARQUIVO_PAINEIS } from '../src/etapas'
import { CONJUNTOS, CONJUNTO_DA_PECA } from '../src/transmissao'

// Lote 17: a carroceria em painéis do catálogo. O que se confere aqui sai só de arquivos que vão para o git
// (parts.json, aberturas.json, paineis*.json, os dois glb); o catálogo GM, privado, só entra se existir.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T | undefined => (existsSync(raiz + caminho) ? (JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T) : undefined)

type Medido = { pos: number[]; dim: number[]; min: number[]; max: number[]; triangulos: number; area_pele_mm2: number; volume_mm3: number; tipo: string }
const semente = ler<{ paineis: { id: string; fonte: string; espessura_mm: number }[] }>('data/paineis.json')!
const medido = ler<{ painel: Record<string, Medido>; resumo: { area_pele_paineis_mm2: number; area_pele_original_mm2: number } }>('data/paineis_medido.json')!
const catalogo = ler<CatalogoGm>('data/catalogo_gm.json')

const paineis = pecas.filter((p) => p.sistema === 'carroceria')

type Caixa = { min: Vector3; max: Vector3 }
const caixas = new Map<string, Caixa>()
let envoltoria: Caixa

const local = (n: Node) => new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))
function caixaDe(n: Node, m: Matrix4, c: Caixa) {
  const mesh = n.getMesh()
  if (mesh)
    for (const p of mesh.listPrimitives()) {
      const a = p.getAttribute('POSITION')!
      for (let i = 0; i < a.getCount(); i++) {
        const v = new Vector3(...(a.getElement(i, [0, 0, 0]) as [number, number, number])).applyMatrix4(m).multiplyScalar(1000) // glb em m, o resto em mm
        c.min.min(v)
        c.max.max(v)
      }
    }
  for (const f of n.listChildren()) caixaDe(f, m.clone().multiply(local(f)), c)
}
const vazia = (): Caixa => ({ min: new Vector3(Infinity, Infinity, Infinity), max: new Vector3(-Infinity, -Infinity, -Infinity) })

beforeAll(async () => {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
  const ler = async (arq: string) => io.readBinary(new Uint8Array(readFileSync(`${raiz}public/models/${arq}`)))
  const doc = await ler(ARQUIVO_PAINEIS)
  for (const n of doc.getRoot().listScenes()[0].listChildren()) {
    const c = vazia()
    caixaDe(n, local(n), c)
    caixas.set(n.getName(), c)
  }
  const orig = await ler('lataria.glb')
  const mono = orig.getRoot().listNodes().find((n) => n.getName() === 'monobloco')!
  envoltoria = vazia()
  caixaDe(mono, local(mono), envoltoria)
}, 60_000)

describe('carroceria em painéis', () => {
  it('há painéis, e eles são o sistema "carroceria"', () => {
    expect(paineis.length).toBeGreaterThanOrEqual(60)
    expect(new Set(paineis.map((p) => p.id)).size).toBe(paineis.length)
    expect(new Set(pecas.map((p) => p.id)).size).toBe(pecas.length)
  })

  it('todo painel tem chapa de espessura estimada e a junta com que se prende', () => {
    for (const p of paineis) {
      expect(p.espessura_mm, p.id).toBeGreaterThan(0)
      expect(p.espessura_mm, p.id).toBeLessThanOrEqual(5)
      expect(p.estimado, p.id).toBe(true)
      expect(['soldado', 'aparafusado', 'articulado'], p.id).toContain(p.junta)
      expect(p.secao_gm, p.id).toBeTruthy()
    }
    // a espessura de parts.json é a da semente que gerou a geometria
    for (const s of semente.paineis) expect(pecas.find((p) => p.id === s.id)?.espessura_mm, s.id).toBe(s.espessura_mm)
  })

  it('cada painel "_e" tem o "_d" espelhado, no parts.json e no glb', () => {
    const lados = paineis.filter((p) => p.id.endsWith('_e'))
    expect(lados.length).toBeGreaterThan(20)
    for (const e of lados) {
      const d = paineis.find((p) => p.id === e.id.slice(0, -2) + '_d')
      expect(d, e.id).toBeDefined()
      expect(d!.geo.pos[2], e.id).toBeCloseTo(-e.geo.pos[2], 3)
      expect(d!.geo.pos[0], e.id).toBeCloseTo(e.geo.pos[0], 3)
      expect(d!.espessura_mm).toBe(e.espessura_mm)
      const ce = caixas.get(e.id)!
      const cd = caixas.get(d!.id)!
      expect(Math.abs(cd.min.z - (-ce.max.z)), e.id).toBeLessThan(0.15)
      expect(Math.abs(cd.max.z - (-ce.min.z)), e.id).toBeLessThan(0.15)
      expect(Math.abs(cd.min.x - (ce.min.x)), e.id).toBeLessThan(0.15)
      expect(Math.abs(cd.max.y - (ce.max.y)), e.id).toBeLessThan(0.15)
    }
  })

  it('todo painel tem um node com malha no glb, e fica dentro da envoltória da lataria (com 6 mm de margem)', () => {
    const e = envoltoria
    for (const p of paineis) {
      const c = caixas.get(p.id)
      expect(c, p.id).toBeDefined()
      expect(Number.isFinite(c!.min.x), p.id).toBe(true)
      for (const eixo of ['x', 'y', 'z'] as const) {
        expect(c!.min[eixo], `${p.id} ${eixo} min`).toBeGreaterThanOrEqual(e.min[eixo] - 6)
        expect(c!.max[eixo], `${p.id} ${eixo} max`).toBeLessThanOrEqual(e.max[eixo] + 6)
      }
    }
  })

  it('a caixa de geo de cada painel é a medida do glb (o app encaixa os placeholders nela)', () => {
    for (const p of paineis) {
      const m = medido.painel[p.id]
      expect(m, p.id).toBeDefined()
      p.geo.dim!.forEach((v, i) => expect(v, `${p.id} dim[${i}]`).toBeCloseTo(m.dim[i], 2))
      const c = caixas.get(p.id)!
      expect(c.max.x - c.min.x, p.id).toBeCloseTo(m.dim[0], 1)
    }
  })

  it('a união dos painéis cobre a lataria original: diferença de área e de volume (área × espessura) abaixo de 5 %', () => {
    const { area_pele_paineis_mm2: dos_paineis, area_pele_original_mm2: original } = medido.resumo
    expect(Math.abs(dos_paineis - original) / original).toBeLessThan(0.05)
    // volume da chapa: só os painéis cortados da malha (os de CAD e os derivados são estrutura nova, sem original)
    const esp = new Map(semente.paineis.map((s) => [s.id, s.espessura_mm]))
    let vPaineis = 0
    let vOriginal = 0
    for (const [id, m] of Object.entries(medido.painel)) {
      if (m.tipo !== 'malha') continue
      const t = esp.get(id) ?? esp.get(id.replace(/_d$/, '_e'))!
      vPaineis += m.volume_mm3
      vOriginal += m.area_pele_mm2 * t
    }
    expect(vPaineis).toBeGreaterThan(0)
    expect(Math.abs(vPaineis - vOriginal) / vOriginal).toBeLessThan(0.05)
  })

  it('o volume de cada painel de malha é o da chapa mais a aba de solda e as paredes (até 2x)', () => {
    for (const [id, m] of Object.entries(medido.painel)) {
      if (m.tipo !== 'malha') continue
      const t = semente.paineis.find((s) => s.id === id || s.id === id.replace(/_d$/, '_e'))!.espessura_mm
      expect(m.volume_mm3, id).toBeGreaterThan(0)
      expect(m.volume_mm3 / (m.area_pele_mm2 * t), id).toBeLessThan(2)
    }
  })

  it('os painéis de abertura apontam para uma abertura que existe, com pivô (a "_d" usa a "_d")', () => {
    const com = paineis.filter((p) => p.abertura)
    expect(com.length).toBeGreaterThan(10)
    for (const p of com) {
      const a = aberturaPorId.get(p.abertura!)
      expect(a, p.id).toBeDefined()
      expect(a!.pivo, p.id).toHaveLength(3)
      if (p.id.endsWith('_d')) expect(p.abertura!.endsWith('_d') || !/_e$/.test(p.abertura!), p.id).toBe(true)
    }
    expect(new Set(com.map((p) => p.abertura))).toEqual(new Set(['capo', 'tampa_porta_malas', 'porta_diant_e', 'porta_diant_d', 'porta_tras_e', 'porta_tras_d']))
  })

  it('só os painéis do catálogo aparecem na lataria própria; o monobloco sai e a escaneada fica sem painéis', () => {
    const teto = paineis.find((p) => p.id === 'teto')!
    const mono = pecas.find((p) => p.id === 'monobloco')!
    expect(escondidaPorCarroceria(teto, 'propria')).toBe(false)
    expect(escondidaPorCarroceria(teto, 'escaneada')).toBe(true)
    expect(escondidaPorCarroceria(teto, undefined)).toBe(true)
    expect(escondidaPorCarroceria(mono, 'propria')).toBe(true)
    expect(escondidaPorCarroceria(mono, 'escaneada')).toBe(false)
    expect(escondidaPorCarroceria(pecas.find((p) => p.id === 'bloco')!, 'propria')).toBe(false)
  })

  it('a vista explodida da carroceria leva todos os painéis com caminho, e só eles', () => {
    const desloc = CONJUNTOS.carroceria.deslocamento
    // os painéis e, desde o lote 19, as peças presas a eles (campo hospedeiro: vidros, frisos, forros...), que herdam o caminho
    const comCaminho = pecas.filter((p) => p.explode && (p.sistema === 'carroceria' || p.hospedeiro))
    expect(comCarroceriaIds()).toEqual(comCaminho.map((p) => p.id).sort())
    expect(comCaminho.filter((p) => p.sistema === 'carroceria').length).toBeGreaterThanOrEqual(paineis.length - 2)
    for (const p of comCaminho) expect(CONJUNTO_DA_PECA[p.id], p.id).toBe('carroceria')
    // o lado D é o espelho do E em z
    for (const [id, d] of Object.entries(desloc)) {
      if (!id.endsWith('_e')) continue
      expect(desloc[id.slice(0, -2) + '_d'][2], id).toBeCloseTo(-d[2] || 0, 6)
    }
    function comCarroceriaIds() {
      return Object.keys(desloc).sort()
    }
  })

  it('os painéis soldados são avisados como tais, e os com número GM mostram o do item na figura', () => {
    expect(paineis.filter((p) => p.junta === 'soldado').length).toBeGreaterThan(30)
    expect(paineis.filter((p) => p.rotulo).length).toBeGreaterThan(15)
    for (const p of paineis.filter((q) => q.rotulo)) expect(Number(p.rotulo), p.id).toBeGreaterThan(0)
  })

  it('o glb dos painéis é público: não depende de arquivo privado e cabe no teto de 1 MB do carregamento sob demanda', () => {
    const bytes = readFileSync(`${raiz}public/models/${ARQUIVO_PAINEIS}`).byteLength
    expect(bytes).toBeLessThan(1_000_000)
    const dados = readFileSync(`${raiz}.gitignore`, 'utf-8')
    expect(dados).toContain(`!public/models/${ARQUIVO_PAINEIS}`)
    // nenhum painel aponta para os arquivos fora do git
    for (const p of paineis) expect(p.glb, p.id).toMatch(/^lataria_paineis\.glb#/)
    expect(JSON.stringify(rawParts)).not.toMatch(/carroceria\.glb#(?!monobloco)/)
  })

  it.skipIf(!catalogo)('todo pn_gm dos painéis existe no catálogo e aplica ao carro (ligados só os inequívocos)', () => {
    const aplicam = new Set(catalogo!.itens.filter((i) => situacao(i) === 'aplica').map((i) => i.pn))
    const ligados = paineis.filter((p) => p.pn_gm?.length)
    expect(ligados.length).toBeGreaterThan(30)
    for (const p of ligados) for (const n of p.pn_gm!) expect(aplicam.has(n), `${p.id}: ${n}`).toBe(true)
    // nenhum número em dois painéis diferentes (só o par E/D e as dobradiças de cima e de baixo da mesma porta, que são a mesma peça, dividem o seu)
    const dono = new Map<string, string>()
    for (const p of ligados)
      for (const n of p.pn_gm!) {
        const base = p.id.replace(/_(sup|inf)(?=_[ed]$)/, '').replace(/_[ed]$/, '') // a mesma dobradiça serve em cima e embaixo
        expect(dono.get(n) ?? base, n).toBe(base)
        dono.set(n, base)
      }
  })
})
