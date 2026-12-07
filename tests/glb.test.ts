import { existsSync, readFileSync, statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO, type Node } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Euler, Matrix4, Quaternion, Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { aberturas, anguloDe } from '../src/aberturas'
import { pecas } from '../src/data'
import { ARQUIVO_DETALHE, ARQUIVO_PAINEIS, ARQUIVO_PRINCIPAL, ehDetalhe } from '../src/etapas'
import { ehMovelInterna } from '../src/motor'

const caminho = (arquivo: string) => fileURLToPath(new URL(`../public/models/${arquivo}`, import.meta.url))
// carroceria.glb deriva de um modelo licenciado e fica fora do git: sem ele o app usa o placeholder
const temCarroceria = existsSync(caminho('carroceria.glb'))
const comGlb = pecas.filter((p) => p.glb && (temCarroceria || !p.glb.startsWith('carroceria.glb#')))
const doNode = comGlb.filter((p) => p.glb_transform === 'node')

type NoGlb = { pos: number[]; rot: number[]; escala: number[]; temMalha: boolean; filhos: string[]; copias: number[][]; materiais: string[]; min: number[]; max: number[]; tris: number; vertices: Vector3[] }
const nodes = new Map<string, NoGlb>()
const imagens = new Map<string, { tipo: string; lado: number }[]>()
const extensoes = new Map<string, string[]>()

const local = (n: Node) =>
  new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))

/** Malhas do node e de tudo abaixo dele, com a matriz relativa ao node. */
function malhas(n: Node, m = new Matrix4()): { no: Node; m: Matrix4 }[] {
  const aqui = n.getMesh() ? [{ no: n, m }] : []
  return [...aqui, ...n.listChildren().flatMap((f) => malhas(f, m.clone().multiply(local(f))))]
}

beforeAll(async () => {
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
  for (const arquivo of new Set([...comGlb.map((p) => p.glb!.split('#')[0]), 'lataria.glb'])) {
    const doc = await io.readBinary(new Uint8Array(readFileSync(caminho(arquivo))))
    extensoes.set(arquivo, doc.getRoot().listExtensionsUsed().map((e) => e.extensionName))
    imagens.set(arquivo, doc.getRoot().listTextures().map((t) => ({ tipo: t.getMimeType(), lado: Math.max(...t.getSize()!) })))
    for (const n of doc.getRoot().listNodes()) {
      const prims = malhas(n).flatMap(({ no, m }) => no.getMesh()!.listPrimitives().map((p) => ({ p, m })))
      // no referencial do pai do node (nas peças, o do carro); os filhos desfazem a quantização
      const vertices: Vector3[] = []
      for (const { p, m } of prims) {
        const a = p.getAttribute('POSITION')!
        const total = local(n).multiply(m)
        for (let i = 0; i < a.getCount(); i++)
          vertices.push(new Vector3(...(a.getElement(i, [0, 0, 0]) as [number, number, number])).applyMatrix4(total))
      }
      const limite = (f: (a: number, b: number) => number) =>
        (['x', 'y', 'z'] as const).map((e) => vertices.reduce((s, v) => f(s, v[e]), vertices[0]?.[e] ?? 0))
      const filhos = n.listChildren()
      nodes.set(`${arquivo}#${n.getName()}`, {
        pos: n.getTranslation(),
        rot: n.getRotation(),
        escala: n.getScale(),
        temMalha: prims.length > 0,
        materiais: prims.map(({ p }) => p.getMaterial()?.getName() ?? ''),
        filhos: filhos.map((f) => f.getName()),
        copias: filhos.map((f) => f.getTranslation()),
        min: limite(Math.min),
        max: limite(Math.max),
        tris: prims.reduce((s, { p }) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0),
        vertices,
      })
    }
  }
}, 60_000)

describe('modelos glb', () => {
  it('todo id com glb tem um node com malha no arquivo (inclusive os _d)', () => {
    expect(comGlb.length).toBeGreaterThan(0)
    expect(comGlb.filter((p) => !nodes.get(p.glb!)?.temMalha).map((p) => p.id)).toEqual([])
    for (const p of doNode) expect(p.glb!.split('#')[1]).toBe(p.id)
  })

  it('peça com instâncias tem um filho por cópia, na posição dela', () => {
    const grupos = doNode.filter((p) => p.instancias)
    expect(grupos.length).toBeGreaterThan(0)
    for (const p of grupos) {
      const { copias } = nodes.get(p.glb!)!
      expect(copias.length, p.id).toBe(p.instancias!.length)
      const xs = copias.map((c) => c[0]).sort((a, b) => a - b)
      p.instancias!.map((i) => i.pos[0] / 1000).sort((a, b) => a - b).forEach((x, k) => expect(xs[k]).toBeCloseTo(x, 5))
    }
  })

  it('transformação dos nodes segue a convenção de eixos do app', () => {
    for (const p of doNode) {
      const n = nodes.get(p.glb!)!
      p.geo.pos.forEach((v, i) => expect(n.pos[i], `${p.id} pos[${i}]`).toBeCloseTo(v / 1000, 5))
      const [x, y, z] = (p.geo.rot ?? [0, 0, 0]).map((g) => (g * Math.PI) / 180)
      const esperado = new Quaternion().setFromEuler(new Euler(x, y, z))
      expect(Math.abs(esperado.dot(new Quaternion().fromArray(n.rot))), `${p.id} rot`).toBeCloseTo(1, 5)
      n.escala.forEach((s) => expect(s, `${p.id} escala`).toBeCloseTo(1, 5))
    }
  })

  it('estrutura e chapas de suporte em grafite, distintas da lataria', () => {
    const materiais = (id: string) => nodes.get(pecas.find((p) => p.id === id)!.glb!)!.materiais
    for (const id of ['longarina_e', 'longarina_d', 'travessa_diant', 'assoalho', 'assoalho_tras'])
      expect(materiais(id), id).toEqual(['fundo_grafite'])
    for (const id of ['barra_estab_diant', 'suportes_escape', 'braco_intermediario']) {
      expect(materiais(id), id).toContain('fundo_grafite')
      expect(materiais(id).length, id).toBeGreaterThan(1)
    }
  })

  it('os dois arquivos juntos têm todos os nodes das peças', () => {
    const dasPecas = doNode.filter((p) => p.id !== 'monobloco')
    // o acabamento externo (lote 18) e o interior (lote 19) são procedurais: não têm node em glb nenhum
    // as peças procedurais da mecânica (lote 20) também não têm node: a forma delas está em data/mecanica20.json
    expect(dasPecas.length).toBe(pecas.filter((p) => p.sistema !== 'acabamento' && p.sistema !== 'interior' && !(p.forma && !p.glb)).length - 1)
    for (const p of dasPecas) expect([ARQUIVO_PRINCIPAL, ARQUIVO_DETALHE, ARQUIVO_PAINEIS], p.id).toContain(p.glb!.split('#')[0])
    expect(dasPecas.filter((p) => !nodes.get(p.glb!)?.temMalha).map((p) => p.id)).toEqual([])
  })

  it('o principal leva a primeira etapa; as internas do motor ficam no de detalhe', () => {
    for (const id of ['travessa_diant', 'longarina_d', 'assoalho', 'tanque', 'bloco', 'cabecote', 'radiador', 'cambio',
      'carcaca_eixo', 'roda_diant_e', 'roda_tras_d'])
      expect(nodes.has(`${ARQUIVO_PRINCIPAL}#${id}`), id).toBe(true)
    expect(pecas.filter(ehMovelInterna).filter((p) => !ehDetalhe(p)).map((p) => p.id)).toEqual([])
    // cada node num arquivo só
    for (const p of doNode.filter(ehDetalhe)) expect(nodes.has(`${ARQUIVO_PRINCIPAL}#${p.id}`), p.id).toBe(false)
  })

  it('malhas quantizadas com Draco; texturas WebP de no máximo 1024 px, só no principal', () => {
    for (const a of [ARQUIVO_PRINCIPAL, ARQUIVO_DETALHE])
      expect(extensoes.get(a), a).toEqual(expect.arrayContaining(['KHR_draco_mesh_compression', 'KHR_mesh_quantization']))
    const texturas = imagens.get(ARQUIVO_PRINCIPAL)!
    expect(texturas.length).toBeGreaterThan(0)
    for (const t of texturas) {
      expect(t.tipo).toBe('image/webp')
      expect(t.lado).toBeLessThanOrEqual(1024)
    }
    expect(imagens.get(ARQUIVO_DETALHE)).toEqual([])
    // sem textura própria, todo material texturizado do detalhe precisa existir no principal
    // (os lisos da parte elétrica, "el_" e "fio_", o latão e a lona de freio não dependem dele)
    const de = (a: string) => new Set([...nodes].filter(([k]) => k.startsWith(`${a}#`)).flatMap(([, n]) => n.materiais))
    expect([...de(ARQUIVO_DETALHE)].filter((m) => !/^(el|fio)_|^(latao|lona_freio)$/.test(m) && !de(ARQUIVO_PRINCIPAL).has(m))).toEqual([])
  })

  it('os glb das peças somam menos de 6 MB', () => {
    const total = [ARQUIVO_PRINCIPAL, ARQUIVO_DETALHE].reduce((s, a) => s + statSync(caminho(a)).size, 0)
    expect(total).toBeLessThan(6 * 1024 * 1024)
  })
})

describe('lataria.glb', () => {
  const lataria = () => nodes.get('lataria.glb#monobloco')!

  it('node monobloco com um filho por grupo, sem deslocamento, na posição da geo', () => {
    const n = lataria()
    const grupos = ['borrachas', 'caixas_roda', 'cromados', 'interior', 'janelas', 'lataria', 'vidros']
    expect([...n.filhos].sort()).toEqual([...grupos, ...aberturas.map((a) => a.id)].sort())
    n.filhos.forEach((f, k) => grupos.includes(f) && expect(n.copias[k], f).toEqual([0, 0, 0]))
    const { pos } = pecas.find((p) => p.id === 'monobloco')!.geo
    pos.forEach((v, i) => expect(n.pos[i]).toBeCloseTo(v / 1000, 5))
    expect([...new Set(n.materiais)].sort()).toEqual(
      ['borracha_preta', 'cromado', 'fundo_caixa_roda', 'interior_cinza_fosco', 'pintura_preta_metalica',
        'vidro_escuro', 'vidro_janela'])
  })

  it('as lâmpadas são nodes próprios, com o id e na posição da peça', () => {
    const lampadas = pecas.filter((p) => p.id !== 'monobloco' && p.glb_proprio)
    expect(lampadas).toHaveLength(9)
    for (const p of lampadas) {
      const n = nodes.get(p.glb_proprio!)!
      expect(n?.temMalha, p.id).toBe(true)
      p.geo.pos.forEach((v, i) => expect(n.pos[i], `${p.id} pos[${i}]`).toBeCloseTo(v / 1000, 5))
    }
    expect(nodes.get('lataria.glb#lanterna_tras_d')!.materiais).toContain('lanterna_vermelha')
    expect(nodes.get('lataria.glb#farolete_e')!.materiais).toContain('lanterna_ambar')
  })

  it('nas cotas do veículo', () => {
    const n = lataria()
    expect(n.min[0]).toBeCloseTo(-2.6585, 2) // balanço traseiro
    expect(n.max[0]).toBeCloseTo(2.1855, 2) // balanço dianteiro
    expect(n.max[1]).toBeCloseTo(1.388, 2)
    expect(n.max[2]).toBeCloseTo(-n.min[2], 2)
    expect(n.max[2] - n.min[2]).toBeGreaterThan(1.766) // retrovisores para fora
    expect(n.max[2] - n.min[2]).toBeLessThan(2.05)
  })

  it('malha leve, versionada no git', () => {
    expect(lataria().tris).toBeGreaterThan(10_000)
    expect(lataria().tris).toBeLessThanOrEqual(45_000)
    expect(statSync(caminho('lataria.glb')).size).toBeLessThan(1024 * 1024)
  })
})

describe('aberturas da lataria própria', () => {
  const no = (id: string) => nodes.get(`lataria.glb#${id}`)!
  const monobloco = pecas.find((p) => p.id === 'monobloco')!

  /** Dobradiça e vértices (m, referencial do carro) da abertura na fração dada. */
  function girada(id: string, fracao: number) {
    const a = aberturas.find((x) => x.id === id)!
    const base = new Vector3(...monobloco.geo.pos).multiplyScalar(0.001)
    const pivo = base.clone().add(new Vector3(...(no(id).pos as [number, number, number])))
    const eixo = new Vector3(+(a.eixo === 'x'), +(a.eixo === 'y'), +(a.eixo === 'z'))
    const pontos = no(id).vertices.map((v) => v.clone().add(base).sub(pivo).applyAxisAngle(eixo, anguloDe(a, fracao)).add(pivo))
    return { pivo, pontos }
  }
  const maximo = (v: Vector3[], f: (p: Vector3) => number) => v.reduce((s, p) => Math.max(s, f(p)), -Infinity)
  const portas = aberturas.filter((a) => a.eixo === 'y')

  it('cada uma é um node com malha, com o pivô na dobradiça', () => {
    for (const a of aberturas) expect(no(a.id)?.temMalha, a.id).toBe(true)
    // portas: na coluna da frente; tampa: na base do vigia (nada fica à frente delas)
    for (const id of [...portas.map((a) => a.id), 'tampa_porta_malas']) {
      const { pivo, pontos } = girada(id, 0)
      expect(maximo(pontos, (p) => p.x) - pivo.x, id).toBeLessThan(0.03)
    }
    // capô: na base do para-brisa (nada fica atrás)
    const capo = girada('capo', 0)
    expect(maximo(capo.pontos, (p) => -p.x) + capo.pivo.x).toBeLessThan(0.03)
    expect(girada('porta_diant_e', 0).pivo.z).toBeLessThan(-0.7)
    expect(girada('porta_diant_d', 0).pivo.z).toBeGreaterThan(0.7)
  })

  it('capô e tampa sobem; portas vão para fora', () => {
    for (const id of ['capo', 'tampa_porta_malas'])
      expect(maximo(girada(id, 1).pontos, (p) => p.y), id).toBeGreaterThan(maximo(girada(id, 0).pontos, (p) => p.y) + 0.4)
    for (const a of portas) {
      const s = a.id.endsWith('_d') ? 1 : -1
      expect(maximo(girada(a.id, 1).pontos, (p) => s * p.z), a.id)
        .toBeGreaterThan(maximo(girada(a.id, 0).pontos, (p) => s * p.z) + 0.2)
    }
  })

  it('portas abertas não entram nas colunas do elevador', () => {
    // coluna em x = 0 e |z| = 1,45 m, com 0,22 × 0,30 (Workshop.tsx)
    for (const a of portas)
      for (const f of [0.25, 0.5, 0.75, 1])
        expect(girada(a.id, f).pontos.filter((p) => Math.abs(p.x) < 0.11 && Math.abs(p.z) > 1.3).length, `${a.id} ${f}`).toBe(0)
  })
})

describe.skipIf(!temCarroceria)('carroceria.glb', () => {
  it('node monobloco nas dimensões do veículo e com ~120 mil triângulos', () => {
    const n = nodes.get('carroceria.glb#monobloco')!
    expect(n.min[0]).toBeCloseTo(-2.6585, 2) // traseira
    expect(n.max[0]).toBeCloseTo(2.1855, 2) // frente
    expect(n.max[1]).toBeCloseTo(1.388, 2) // teto
    expect(n.max[2] - n.min[2]).toBeGreaterThan(1.766) // lataria + retrovisores
    expect(n.max[2] - n.min[2]).toBeLessThan(2.05)
    expect(n.tris).toBeGreaterThan(100_000)
    expect(n.tris).toBeLessThan(130_000)
  })
})
