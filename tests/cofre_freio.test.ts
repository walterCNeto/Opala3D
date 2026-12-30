import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { beforeAll, describe, expect, it } from 'vitest'
import { NodeIO, type Node } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Matrix4, Triangle, Vector3 } from 'three'
import malhasAcabamento from '../data/acabamento_malhas.json'
import { construir, type Forma, type Malhas } from '../src/acabamento_geom'
import { pecas } from '../src/data'
import { matrizDoGrupo } from '../src/interior_transf'
import { linhaPorId } from '../src/linhas'

// Cofre (foto do carro): compressor preso ao motor, acumulador junto dele, e freio de mão com o pivô atrás e a manopla para a frente.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T => JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T
type Caixa = { min: number[]; max: number[] }
type Lim = Record<string, Caixa>
type Transf = { fonte: string; rot: { c: number[]; eixo: number[]; de: number; ate: number } }
type Prim = { p: string; g?: string; a?: number[]; b?: number[]; r?: number }
const mec = ler<{ limites: Lim }>('data/mecanica20.json')
const interior = ler<{ formas: Record<string, { prims: Prim[]; anim: { alavanca: { transf: Transf[] } } }>; limites: Lim }>('data/interior.json')
const porId = new Map(pecas.map((p) => [p.id, p]))
/** caixa da peça no carro: a geo, deslocada e dimensionada pelo envelope da malha quando ele existe */
const caixaGeo = (id: string): Caixa => {
  const g = porId.get(id)!.geo as { pos: number[]; dim: number[]; envelope?: { dim: number[]; centro: number[] } }
  const c = g.envelope ? g.pos.map((v, i) => v + g.envelope!.centro[i]) : g.pos
  const d = g.envelope ? g.envelope.dim : g.dim
  return { min: c.map((v, i) => v - d[i] / 2), max: c.map((v, i) => v + d[i] / 2) }
}
const centroDe = (b: Caixa) => b.min.map((v, i) => (v + b.max[i]) / 2)
/** folga entre duas caixas alinhadas aos eixos (mm): negativa se se cruzam */
const folga = (a: Caixa, b: Caixa) => Math.max(...[0, 1, 2].map((i) => Math.max(a.min[i] - b.max[i], b.min[i] - a.max[i])))
/** menor distância (mm) do eixo vertical da lata (x, z fixos) aos segmentos de uma linha */
const distAoEixo = (pontos: number[][], c: number[], y0: number, y1: number) => {
  let menor = Infinity
  for (let i = 0; i + 1 < pontos.length; i++)
    for (let k = 0; k <= 40; k++) {
      const q = pontos[i].map((v, j) => v + ((pontos[i + 1][j] - v) * k) / 40)
      const y = Math.min(Math.max(q[1], y0), y1)
      menor = Math.min(menor, Math.hypot(q[0] - c[0], q[1] - y, q[2] - c[2]))
    }
  return menor
}

describe('compressor do A/C preso ao motor, como na foto', () => {
  const comp = caixaGeo('compressor_ar')
  const cc = centroDe(comp)
  const bloco = caixaGeo('bloco')
  const polia = caixaGeo('polia_compressor_ar')
  const correia = mec.limites.correia_compressor_ar
  const virabrequim = caixaGeo('polia_virabrequim')

  it('na frente do motor, do lado do passageiro, a menos de 150 mm do bloco, preso pelo suporte', () => {
    expect(cc[2]).toBeGreaterThan(0) // +z = passageiro
    expect(comp.min[0]).toBeGreaterThanOrEqual(bloco.max[0]) // na frente do bloco, não dentro dele
    expect(folga(comp, bloco)).toBeLessThan(150)
    const sup = mec.limites.suporte_compressor_ar
    expect(Math.abs(sup.min[0] - bloco.max[0])).toBeLessThan(30) // a chapa encosta na frente do bloco
    expect(folga(comp, sup)).toBeLessThan(5) // e segura o compressor
    expect(comp.min[1]).toBeGreaterThan(bloco.min[1] - 100) // na altura do bloco, não pendurado lá embaixo
  })

  it('alinhado à polia do virabrequim e tocado pela correia', () => {
    const planoCorreia = (correia.min[0] + correia.max[0]) / 2
    expect(Math.abs(centroDe(polia)[0] - planoCorreia)).toBeLessThan(6)
    expect(planoCorreia).toBeGreaterThan(virabrequim.min[0])
    expect(planoCorreia).toBeLessThan(virabrequim.max[0] + 10) // mesmo plano da polia do virabrequim
    // a correia vai do virabrequim (z 0) até o eixo da polia do compressor
    const pc = centroDe(polia)
    expect(correia.min[2]).toBeLessThan(virabrequim.max[2])
    expect(correia.max[2]).toBeGreaterThan(pc[2])
    expect(correia.min[1]).toBeLessThan(pc[1])
    expect(correia.max[1]).toBeGreaterThan(pc[1])
  })

  it('folgas por envelope: bateria, motor, caixa do evaporador e o defletor do radiador', () => {
    expect(folga(comp, caixaGeo('bateria'))).toBeGreaterThan(100)
    expect(folga(comp, caixaGeo('bandeja_bateria'))).toBeGreaterThan(100)
    expect(folga(comp, caixaGeo('radiador'))).toBeGreaterThan(50)
    expect(folga(comp, caixaGeo('alternador'))).toBeGreaterThan(50)
    expect(folga(comp, caixaGeo('bomba_direcao_hidraulica'))).toBeGreaterThan(50)
    expect(folga(comp, mec.limites.defletor_radiador)).toBeGreaterThan(0)
    expect(folga(comp, mec.limites.caixa_evaporador_saida)).toBeGreaterThan(500)
    expect(folga(comp, bloco)).toBeGreaterThanOrEqual(0)
    expect(folga(caixaGeo('embreagem_compressor_ar'), caixaGeo('radiador'))).toBeGreaterThan(50)
  })

  it('continua o compressor do catálogo (malha com número GM), e não a cópia da foto', () => {
    const c = porId.get('compressor_ar')!
    expect(c.glb).toBeTruthy()
    expect(c.pn_gm?.length).toBeGreaterThan(0)
  })
})

describe('acumulador do A/C junto do compressor', () => {
  const ac = mec.limites.acumulador_ac
  const centro = centroDe(ac)
  const comp = caixaGeo('compressor_ar')
  const cc = centroDe(comp)
  const pos = (porId.get('acumulador_ac')!.geo as { pos: number[] }).pos

  it('a menos de 200 mm do compressor, na altura dele (±80 mm), na frente da caixa do evaporador, de pé', () => {
    expect(Math.hypot(centro[0] - cc[0], centro[1] - cc[1], centro[2] - cc[2])).toBeLessThan(200)
    expect(Math.abs(centro[1] - cc[1])).toBeLessThanOrEqual(80)
    expect(ac.min[0]).toBeGreaterThan(mec.limites.caixa_evaporador_saida.max[0])
    expect(centro[2]).toBeGreaterThan(0) // lado do passageiro
    const dim = ac.max.map((v, i) => v - ac.min[i])
    expect(dim[1]).toBeGreaterThan(dim[0]) // mais alto que largo: de pé, como o cilindro da foto
    expect(dim[1]).toBeGreaterThan(dim[2])
    for (const i of [0, 2]) expect(Math.abs(pos[i] - centro[i])).toBeLessThan(1) // a caixa de geo acompanha a forma
  })

  it('a sucção passa pelo acumulador: evaporador -> acumulador -> compressor; o tubo de orifício fica na linha de líquido', () => {
    const entra = linhaPorId.get('ac_succao_evaporador')!
    const sai = linhaPorId.get('ac_succao')!
    expect([entra.origem.peca, entra.destino.peca]).toEqual(['evaporador', 'acumulador_ac'])
    expect([sai.origem.peca, sai.destino.peca]).toEqual(['acumulador_ac', 'compressor_ar'])
    const liq = linhaPorId.get('ac_liquido_evaporador')!
    expect([liq.origem.peca, liq.destino.peca]).toEqual(['condensador', 'tubo_expansao']) // o tubo de orifício entra direto na boca do evaporador
    expect(liq.isenta).toBeUndefined() // a folga é medida por malha: não há mais isenção por caixa
    expect(linhaPorId.has('ac_liquido_secador')).toBe(false)
    // as bocas: a entrada (x - 56) recebe a linha do evaporador, a saída (a 36° da direção -x) leva ao compressor, que está atrás e ao lado
    const fim = entra.pontos[entra.pontos.length - 1]
    const ini = sai.pontos[0]
    const lado = (p: number[]) => Math.hypot(p[0] - centro[0], p[2] - centro[2])
    expect(fim[0]).toBeLessThan(centro[0])
    expect(ini[0]).toBeLessThan(centro[0])
    expect(ini[2]).toBeLessThan(centro[2])
    expect(lado(fim)).toBeLessThan(70)
    expect(lado(ini)).toBeLessThan(70)
    for (const p of [fim, ini]) {
      expect(p[1]).toBeGreaterThan(ac.min[1])
      expect(p[1]).toBeLessThan(ac.max[1])
    }
    expect(entra.pontos[0][0]).toBeLessThan(mec.limites.evaporador.max[0] + 20) // sai do evaporador
    const chegada = sai.pontos[sai.pontos.length - 1]
    expect(Math.hypot(chegada[0] - cc[0], chegada[1] - cc[1], chegada[2] - cc[2])).toBeLessThan(150) // e chega ao compressor
  })

  it('folgas por envelope: bateria, motor, correia, compressor, caixa do evaporador e as linhas vizinhas', () => {
    // (o bloco, o cárter, a bomba d'água, o compressor e o alternador têm caixas que não são o corpo: a folga deles é medida por malha, abaixo)
    for (const id of ['bateria', 'bandeja_bateria', 'radiador']) expect(folga(ac, caixaGeo(id)), id).toBeGreaterThan(10)
    for (const id of ['correia_compressor_ar', 'suporte_compressor_ar', 'defletor_radiador', 'caixa_evaporador_saida', 'caixa_evaporador_entrada', 'evaporador', 'tubo_expansao'])
      expect(folga(ac, mec.limites[id]), id).toBeGreaterThan(10)
    // os cabos da bateria (peças de malha, com o traçado em data/chicote.json) passam acima da lata, sem tocá-la
    const chicote = ler<{ fios: { peca: string; pontos: number[][] }[] }>('data/chicote.json')
    const cabos = chicote.fios.filter((f) => /^cabo_(bateria|terra)$/.test(f.peca))
    expect(cabos.length).toBeGreaterThan(0)
    for (const f of cabos) expect(distAoEixo(f.pontos, centro, ac.min[1], ac.max[1]) - 38 - 8, f.peca).toBeGreaterThan(10)
    // linhas que passam por perto (menos as da própria lata): distância ao eixo, descontando o raio da lata e o da mangueira
    for (const id of ['ac_liquido_evaporador', 'ac_descarga', 'arref_inferior']) {
      const l = linhaPorId.get(id)!
      expect(distAoEixo(l.pontos, centro, ac.min[1], ac.max[1]) - 38 - l.diametro_mm / 2, id).toBeGreaterThan(10)
    }
  })
})

describe('acumulador do A/C: folga por malha (não só por caixa)', () => {
  type Tri = [Vector3, Vector3, Vector3]
  const triangulos = new Map<string, Tri[]>()
  const ALVOS = ['cabo_bateria', 'cabo_terra', 'cabecote', 'tampa_valvulas', 'compressor_ar', 'radiador', 'bateria']
  /** triângulos do node e de tudo abaixo dele, no referencial do carro (mm; o glb está em metros) */
  const coletar = (n: Node, saida: Tri[]) => {
    const m = n.getMesh()
    if (m) {
      const w = n.getWorldMatrix()
      const mat = new Matrix4().fromArray(w as number[])
      for (const p of m.listPrimitives()) {
        const a = p.getAttribute('POSITION')!
        const idx = p.getIndices()!
        const v = Array.from({ length: a.getCount() }, (_, i) =>
          new Vector3(...(a.getElement(i, [0, 0, 0]) as [number, number, number])).applyMatrix4(mat).multiplyScalar(1000))
        for (let i = 0; i + 2 < idx.getCount(); i += 3) saida.push([v[idx.getScalar(i)], v[idx.getScalar(i + 1)], v[idx.getScalar(i + 2)]])
      }
    }
    for (const f of n.listChildren()) coletar(f, saida)
  }
  let acumulador: Tri[] = []

  beforeAll(async () => {
    const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
    for (const arquivo of ['opala.glb', 'opala_detalhe.glb']) {
      const doc = await io.readBinary(new Uint8Array(readFileSync(raiz + 'public/models/' + arquivo)))
      for (const n of doc.getRoot().listNodes()) {
        if (!ALVOS.includes(n.getName())) continue
        const lista: Tri[] = []
        coletar(n, lista)
        if (lista.length) triangulos.set(n.getName(), lista)
      }
    }
    const forma = ler<{ formas: Record<string, Forma> }>('data/mecanica20.json').formas.acumulador_ac
    for (const parte of construir(forma, malhasAcabamento as unknown as Malhas, false)) {
      const pos = parte.geometria.getAttribute('position')
      const idx = parte.geometria.getIndex()
      const v = Array.from({ length: pos.count }, (_, i) => new Vector3().fromBufferAttribute(pos, i).multiplyScalar(1000))
      const n = idx ? idx.count : pos.count
      for (let i = 0; i + 2 < n; i += 3) {
        const k = (j: number) => (idx ? idx.getX(i + j) : i + j)
        acumulador.push([v[k(0)], v[k(1)], v[k(2)]])
      }
    }
  }, 60_000)

  /** menor distância (mm) entre as duas malhas: pontos (vértices, centros e pontas médias) de cada uma contra os triângulos da outra */
  const distancia = (a: Tri[], b: Tri[], corte: number) => {
    const pontos = (ts: Tri[]) => ts.flatMap(([p, q, r]) => [p, q, r, p.clone().add(q).add(r).divideScalar(3), p.clone().add(q).multiplyScalar(0.5), q.clone().add(r).multiplyScalar(0.5)])
    const caixa = (ts: Tri[]) => {
      const mn = new Vector3(Infinity, Infinity, Infinity)
      const mx = new Vector3(-Infinity, -Infinity, -Infinity)
      for (const t of ts) for (const v of t) { mn.min(v); mx.max(v) }
      return { mn, mx }
    }
    const perto = (ts: Tri[], c: { mn: Vector3; mx: Vector3 }) =>
      ts.filter((t) =>
        (['x', 'y', 'z'] as const).every((e) => Math.max(t[0][e], t[1][e], t[2][e]) > c.mn[e] - corte && Math.min(t[0][e], t[1][e], t[2][e]) < c.mx[e] + corte))
    const alvo = new Vector3()
    let menor = Infinity
    const contra = (de: Tri[], para: Tri[]) => {
      const triPara = para.map((t) => new Triangle(...t))
      for (const p of pontos(de)) for (const t of triPara) { t.closestPointToPoint(p, alvo); menor = Math.min(menor, alvo.distanceTo(p)) }
    }
    const vizinhos = perto(b, caixa(a))
    contra(a, vizinhos)
    contra(vizinhos, a)
    return menor
  }

  it('lê as malhas reais das peças vizinhas', () => {
    for (const id of ALVOS) expect(triangulos.get(id)?.length, id).toBeGreaterThan(0)
    expect(acumulador.length).toBeGreaterThan(100)
  })

  it('folga >= 10 mm entre a malha do acumulador e as dos cabos da bateria, do compressor, do radiador, da bateria e do cabeçote', () => {
    for (const id of ALVOS) {
      const d = distancia(acumulador, triangulos.get(id)!, 60)
      if (id === 'compressor_ar') expect(Number.isFinite(d), 'a medida acha o compressor (a menos de 60 mm); sem isso o teste não mede nada').toBe(true)
      // as demais, se estão a mais de 60 mm do acumulador, dão Infinity (folga de sobra)
      expect(d, id).toBeGreaterThanOrEqual(10)
    }
  }, 60_000)
})

describe('freio de mão: pivô atrás, manopla para a frente, puxar = manopla sobe', () => {
  const alav = interior.formas.alavanca_freio_estacionamento
  const man = interior.formas.manopla_freio_estacionamento
  const t = man.anim.alavanca.transf
  const pivo = t[0].rot.c
  const ponta = (f: number) => {
    const prim = man.prims[man.prims.length - 1]
    const m = matrizDoGrupo(t as never, () => f)
    return new Vector3(...prim.b!).multiplyScalar(0.001).applyMatrix4(m).multiplyScalar(1000)
  }

  it('gira em torno do eixo transversal do pivô, curso de ~30°, na mesma pose da alavanca e da manopla', () => {
    expect(Math.abs(t[0].rot.eixo[0])).toBe(0)
    expect(Math.abs(t[0].rot.eixo[1])).toBe(0)
    expect(Math.abs(t[0].rot.eixo[2])).toBe(1)
    expect(Math.abs(t[0].rot.ate - t[0].rot.de)).toBeCloseTo(30, 0)
    expect(JSON.stringify(alav.anim.alavanca.transf)).toBe(JSON.stringify(t))
  })

  it('a manopla fica à frente do pivô (frente do carro = +x) e puxada fica mais alta que solta', () => {
    expect(ponta(0).x).toBeGreaterThan(pivo[0] + 100)
    expect(ponta(1).x).toBeGreaterThan(pivo[0] + 50)
    expect(ponta(1).y).toBeGreaterThan(ponta(0).y + 50)
    expect(Math.abs(ponta(0).z)).toBeLessThan(1) // no plano central, entre os bancos
  })

  it('o pivô e a catraca ficam atrás, entre os bancos, e o cabo sai da base para trás', () => {
    const console_ = interior.limites.console_assoalho
    expect(pivo[0]).toBeLessThan(console_.min[0] - 100) // bem atrás do console
    expect(pivo[0]).toBeLessThan(ponta(0).x)
    const estaticas = alav.prims.filter((p) => !p.g && p.p !== 'caixa')
    const cabo = estaticas.find((p) => Math.min(p.a![0], p.b![0]) < pivo[0] - 40)
    expect(cabo, 'primitiva fixa que sai da base para trás').toBeTruthy()
  })

  it('folgas por envelope: console, bancos e fechos dos cintos, solta e puxada', () => {
    const env = interior.limites.alavanca_freio_estacionamento
    const fecho = interior.limites.fecho_cinto_e
    const espelho = (b: Caixa): Caixa => ({ min: [b.min[0], b.min[1], -b.max[2]], max: [b.max[0], b.max[1], -b.min[2]] })
    expect(folga(env, caixaGeo('travessa_caixa_transmissao'))).toBeGreaterThan(2) // a base não afunda na travessa sob o túnel
    expect(folga(env, caixaGeo('travessa_assoalho_central'))).toBeGreaterThan(2)
    expect(folga(env, interior.limites.console_assoalho)).toBeGreaterThan(5)
    expect(folga(env, fecho)).toBeGreaterThan(5)
    expect(folga(env, espelho(fecho))).toBeGreaterThan(5)
    expect(folga(env, interior.limites.banco_dianteiro_e)).toBeGreaterThan(50)
    for (const f of [0, 1]) {
      const p = ponta(f)
      const caixa = { min: [p.x - 16, p.y - 16, -16], max: [p.x + 16, p.y + 16, 16] }
      expect(folga(caixa, interior.limites.banco_dianteiro_e), `banco f=${f}`).toBeGreaterThan(50)
      expect(folga(caixa, interior.limites.console_assoalho), `console f=${f}`).toBeGreaterThan(50)
      expect(folga(caixa, fecho), `fecho f=${f}`).toBeGreaterThan(50)
      expect(folga(caixa, interior.limites.coifa_alavanca_cambio), `coifa f=${f}`).toBeGreaterThan(50)
    }
  })
})
