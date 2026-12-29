import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO, type Node } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Box3, Matrix4, Quaternion, Ray, Triangle, Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import malhasAcabamento from '../data/acabamento_malhas.json'
import { construir, type Forma, type Malhas } from '../src/acabamento_geom'
import { configuracao } from '../src/catalogoGm'
import { CURSO_DIANT, CURSO_TRAS, VOLANTE_MAX, posesChassi } from '../src/chassi'
import { DESLIGADO, circuitoPorId, disjuntores, energizado, pecasDoCircuito, vidrosComCorrente, type Estado, type Fio } from '../src/circuitos'
import chicote from '../data/chicote.json'
import { pecas } from '../src/data'
import { matrizDoGrupo } from '../src/interior_transf'
import { alvoDoVidro, passoVidro, teclaDoVidro, useVidros } from '../src/useVidros'

// Lote 22c: vidro elétrico (T18) e roda de liga de fábrica (PD8).
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(c: string): T => JSON.parse(readFileSync(raiz + c, 'utf-8')) as T
type Dados = { formas: Record<string, Forma & { curso?: number[] }> }
const acab = ler<Dados>('data/acabamento.json').formas
const interior = ler<Dados>('data/interior.json').formas
const eletrica = ler<Dados>('data/eletrica21.json').formas
const porId = new Map(pecas.map((p) => [p.id, p]))
const PORTAS = ['diant_e', 'diant_d', 'tras_e', 'tras_d']

// ---------------------------------------------------------------- cruzamento de malhas (mm)

type Tri = { t: Triangle; caixa: Box3 }
const tri = (a: Vector3, b: Vector3, c: Vector3): Tri => ({ t: new Triangle(a, b, c), caixa: new Box3().setFromPoints([a, b, c]) })

const raio = new Ray()
const ponto = new Vector3()
function arestaCorta(p: Vector3, q: Vector3, t: Triangle): boolean {
  const comp = p.distanceTo(q)
  if (comp < 1e-6) return false
  raio.set(p, q.clone().sub(p).divideScalar(comp))
  return raio.intersectTriangle(t.a, t.b, t.c, false, ponto) !== null && ponto.distanceTo(p) <= comp
}
const lados = (t: Triangle) => [[t.a, t.b], [t.b, t.c], [t.c, t.a]] as const

/** Número de pares de triângulos que se cruzam. */
function cruzamentos(a: Tri[], b: Tri[]): number {
  const caixaB = b.reduce((s, x) => s.union(x.caixa), new Box3())
  let n = 0
  for (const x of a) {
    if (!x.caixa.intersectsBox(caixaB)) continue
    for (const y of b)
      if (x.caixa.intersectsBox(y.caixa) && (lados(x.t).some(([p, q]) => arestaCorta(p, q, y.t)) || lados(y.t).some(([p, q]) => arestaCorta(p, q, x.t)))) n++
  }
  return n
}

/** Triângulos de uma forma procedural (lado D: espelhada), em mm; `fontes` posa os grupos animados. */
function daForma(forma: Forma, espelho = false, matriz = new Matrix4(), fontes?: Record<string, number>): Tri[] {
  return construir(forma, malhasAcabamento as unknown as Malhas, espelho).flatMap(({ geometria, grupo }) => {
    const g = geometria.index ? geometria.toNonIndexed() : geometria.clone()
    const anim = grupo ? forma.anim?.[grupo]?.transf : undefined
    if (anim && fontes) g.applyMatrix4(matrizDoGrupo(anim, (f) => fontes[f] ?? 0.5))
    const p = g.getAttribute('position')
    const v = (i: number) => new Vector3().fromBufferAttribute(p, i).multiplyScalar(1000).applyMatrix4(matriz)
    return Array.from({ length: p.count / 3 }, (_, k) => tri(v(3 * k), v(3 * k + 1), v(3 * k + 2)))
  })
}

// ---------------------------------------------------------------- malhas dos glb

const glb = new Map<string, Tri[]>()
beforeAll(async () => {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
  const pedidos = {
    'opala.glb': ['roda_diant_e', 'roda_diant_d', 'roda_tras_e', 'roda_tras_d', 'pinca_e', 'pinca_d', 'tambor_tras_e', 'tambor_tras_d'],
    'lataria_paineis.glb': ['caixa_roda_diant_e', 'caixa_roda_diant_d', 'caixa_roda_tras_e', 'caixa_roda_tras_d',
      ...PORTAS.map((p) => `porta_${p.replace('_', '_estrutura_')}`)],
    'opala_detalhe.glb': ['chicote_N'],
  }
  const local = (n: Node) =>
    new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))
  for (const [arquivo, ids] of Object.entries(pedidos)) {
    const doc = await io.readBinary(new Uint8Array(readFileSync(`${raiz}public/models/${arquivo}`)))
    for (const n of doc.getRoot().listNodes()) {
      if (!ids.includes(n.getName())) continue
      const tris: Tri[] = []
      const visita = (no: Node, m: Matrix4) => {
        for (const p of no.getMesh()?.listPrimitives() ?? []) {
          const a = p.getAttribute('POSITION')!
          const idx = p.getIndices()!
          const v = (i: number) =>
            new Vector3(...(a.getElement(idx.getScalar(i), [0, 0, 0]) as [number, number, number])).applyMatrix4(m).multiplyScalar(1000)
          for (let i = 0; i < idx.getCount(); i += 3) tris.push(tri(v(i), v(i + 1), v(i + 2)))
        }
        for (const f of no.listChildren()) visita(f, m.clone().multiply(local(f)))
      }
      const mundo = new Matrix4().fromArray(n.getWorldMatrix())
      visita(n, mundo)
      glb.set(n.getName(), tris)
    }
  }
}, 60_000)

const mover = (tris: Tri[], m?: Matrix4) =>
  m ? tris.map(({ t }) => tri(t.a.clone().applyMatrix4(m), t.b.clone().applyMatrix4(m), t.c.clone().applyMatrix4(m))) : tris

// ----------------------------------------------------------------

describe('configuração: T18 e PD8', () => {
  it('o carro leva vidro elétrico e a roda de liga do catálogo para a série R (PD8, não NX8)', () => {
    expect(configuracao.opcionais).toEqual(expect.arrayContaining(['T18', 'PD8']))
    expect(configuracao.opcionais).not.toContain('NX8')
  })

  it('sem manivelas; 4 interruptores no console, um motor e um chicote por porta', () => {
    expect(pecas.filter((p) => p.id.startsWith('manivela_vidro'))).toEqual([])
    expect(pecas.filter((p) => /^interruptor_vidro_/.test(p.id)).map((p) => p.id).sort()).toEqual(PORTAS.map((p) => `interruptor_vidro_${p}`).sort())
    for (const p of PORTAS) for (const id of [`motor_vidro_${p}`, `chicote_porta_${p}`, `regulador_vidro_${p}`]) expect(porId.has(id), id).toBe(true)
    // dois à frente e dois atrás, um de cada lado
    const pos = PORTAS.map((p) => (porId.get(`interruptor_vidro_${p}`)!.geo as { pos: number[] }).pos)
    expect(pos[0][0]).toBeGreaterThan(pos[2][0])
    expect(Math.sign(pos[0][2])).toBe(-Math.sign(pos[1][2]))
  })
})

describe('circuito N: chave em ignição e disjuntor térmico', () => {
  const estado = (e: Partial<Estado>): Estado => ({ ...DESLIGADO, ...e })
  const n = circuitoPorId.get('N')!
  const fios = (chicote.fios as Fio[]).filter((f) => f.circuito === 'N')

  it('o vidro só sobe (ou desce) com a chave em ignição', () => {
    for (const chave of ['desligada', 'acessorios'] as const) expect(vidrosComCorrente(estado({ ignicao: chave })), chave).toBe(false)
    for (const chave of ['ignicao', 'partida'] as const) expect(vidrosComCorrente(estado({ ignicao: chave })), chave).toBe(true)
    useVidros.setState({ alvo: {} })
    useVidros.getState().alternar('porta_diant_e', false)
    expect(alvoDoVidro(useVidros.getState().alvo, 'porta_diant_e')).toBe(0)
    useVidros.getState().alternar('porta_diant_e', true)
    expect(alvoDoVidro(useVidros.getState().alvo, 'porta_diant_e')).toBe(1)
    // embaixo, sem corrente não sobe; com corrente sobe
    expect(passoVidro(1, 0, 0.5, false)).toBe(1)
    expect(passoVidro(1, 0, 0.5, true)).toBeLessThan(1)
    expect([teclaDoVidro(1, 0, true), teclaDoVidro(0, 1, true), teclaDoVidro(1, 0, false), teclaDoVidro(1, 1, true)]).toEqual([1, 0, 0.5, 0.5])
    useVidros.setState({ alvo: {} })
  })

  it('o disjuntor do circuito novo desliga só os vidros', () => {
    expect(n.disjuntor).toBe(10)
    expect(disjuntores.map((d) => d.pos)).toContain(10)
    const ligado = estado({ ignicao: 'ignicao' })
    const aberto = estado({ ignicao: 'ignicao', queimados: [10] })
    expect(vidrosComCorrente(aberto)).toBe(false)
    const outros = (chicote.fios as Fio[]).filter((f) => f.circuito !== 'N')
    expect(outros.filter((f) => energizado(f, aberto) !== energizado(f, ligado))).toEqual([])
    // antes do disjuntor (bateria) e a bobina do relé continuam com corrente
    expect(fios.filter((f) => energizado(f, aberto)).every((f) => f.de !== 'rele_vidro_eletrico' || f.para === 'terra')).toBe(true)
  })

  it('liga relé, disjuntor, os quatro interruptores e os quatro motores', () => {
    const lista = pecasDoCircuito(n)
    for (const id of ['rele_vidro_eletrico', 'disjuntor_vidro', ...PORTAS.flatMap((p) => [`interruptor_vidro_${p}`, `motor_vidro_${p}`])]) {
      expect(lista, id).toContain(id)
      expect(porId.has(id), id).toBe(true)
    }
  })
})

describe('folgas do vidro elétrico (malhas)', () => {
  it('o vidro desce dentro da porta sem tocar o motor nem o chicote da porta', () => {
    for (const porta of PORTAS) {
      const lado = porta.endsWith('_d')
      const base = porta.replace(/_d$/, '_e')
      const curso = acab[`vidro_porta_${base}`].curso!
      const motor = daForma(acab[`motor_vidro_${base}`], lado)
      const fios = daForma(acab[`chicote_porta_${base}`], lado)
      for (const nivel of [0, 0.25, 0.5, 0.75, 1]) {
        const m = new Matrix4().makeTranslation(curso[0] * nivel, curso[1] * nivel, (lado ? -1 : 1) * curso[2] * nivel)
        const vidro = daForma(acab[`vidro_porta_${base}`], lado, m)
        expect(cruzamentos(motor, vidro), `${porta} motor ${nivel}`).toBe(0)
        expect(cruzamentos(fios, vidro), `${porta} chicote ${nivel}`).toBe(0)
      }
      expect(cruzamentos(motor, fios), `${porta} motor x chicote`).toBe(0)
    }
  }, 60_000)

  it('as teclas balançam sem entrar na moldura; o disjuntor não toca o forro da porta', () => {
    const moldura = daForma(interior.moldura_interruptores_vidro)
    for (const porta of ['diant_e', 'tras_e'])
      for (const lado of [false, true])
        for (const f of [0, 0.5, 1]) {
          const nome = lado ? porta.replace(/_e$/, '_d') : porta
          const forma = interior[`interruptor_vidro_${porta}`]
          const fontes = { [`comando_vidro:porta_${porta}`]: f }
          expect(cruzamentos(daForma(forma, lado, new Matrix4(), fontes), moldura), `${nome} ${f}`).toBe(0)
        }
    expect(cruzamentos(daForma(eletrica.disjuntor_vidro), daForma(interior.painel_porta_diant_e))).toBe(0)
  }, 60_000)
})

// ---------------------------------------------------------------- folga mínima entre malhas

/** Pontos nas arestas dos triângulos, a cada 5 mm no máximo, dentro da `caixa`. */
function amostras(tris: Tri[], caixa: Box3): Vector3[] {
  const out: Vector3[] = []
  for (const { t, caixa: c } of tris) {
    if (!c.intersectsBox(caixa)) continue
    for (const [p, q] of lados(t)) {
      const n = Math.max(1, Math.ceil(p.distanceTo(q) / 5))
      for (let i = 0; i < n; i++) {
        const s = p.clone().lerp(q, i / n)
        if (caixa.containsPoint(s)) out.push(s)
      }
    }
  }
  return out
}
/** true se as malhas se cruzam ou chegam a menos de `min` mm uma da outra. */
function maisPertoQue(a: Tri[], b: Tri[], min: number): boolean {
  const caixa = (x: Tri[]) => x.reduce((s, y) => s.union(y.caixa), new Box3()).expandByScalar(min)
  const perto = (pontos: Vector3[], tris: Tri[]) => {
    const alvo = new Vector3()
    return pontos.some((p) => tris.some((x) => x.caixa.distanceToPoint(p) < min && x.t.closestPointToPoint(p, alvo).distanceTo(p) < min))
  }
  return cruzamentos(a, b) > 0 || perto(amostras(a, caixa(b)), b) || perto(amostras(b, caixa(a)), a)
}

describe('folga de 5 mm nas portas e no console (malhas)', () => {
  it('a medida enxerga o que está perto demais', () => {
    const quadrado = (z: number) => [tri(new Vector3(0, 0, z), new Vector3(50, 0, z), new Vector3(0, 50, z))]
    expect(maisPertoQue(quadrado(0), quadrado(4), 5)).toBe(true)
    expect(maisPertoQue(quadrado(0), quadrado(6), 5)).toBe(false)
  }, 60_000)

  it.each(PORTAS)('porta %s: motor, máquina e chicote longe da estrutura interna e do vidro em todo o curso', (porta) => {
    const lado = porta.endsWith('_d')
    const base = porta.replace(/_d$/, '_e')
    const estrutura = glb.get(`porta_${porta.replace('_', '_estrutura_')}`)!
    const motor = daForma(acab[`motor_vidro_${base}`], lado)
    const fios = daForma(acab[`chicote_porta_${base}`], lado)
    const maquina = acab[`regulador_vidro_${base}`]
    const passo = (curso: number[], k: number) => new Matrix4().makeTranslation(curso[0] * k, curso[1] * k, (lado ? -1 : 1) * curso[2] * k)
    expect(maisPertoQue(motor, estrutura, 5), 'motor x estrutura').toBe(false)
    expect(maisPertoQue(fios, estrutura, 5), 'chicote x estrutura').toBe(false)
    for (const nivel of [0, 0.25, 0.5, 0.75, 1]) {
      const vidro = daForma(acab[`vidro_porta_${base}`], lado, passo(acab[`vidro_porta_${base}`].curso!, nivel))
      // o grupo "fixo" da máquina fica; o resto anda com o curso dela
      const m = ['fixo', 'carro'].flatMap((g) =>
        daForma({ ...maquina, prims: maquina.prims.filter((p) => p.g === g) }, lado, g === 'carro' ? passo(maquina.curso!, nivel) : undefined),
      )
      expect(maisPertoQue(m, estrutura, 5), `máquina x estrutura ${nivel}`).toBe(false)
      for (const [nome, peca] of [['motor', motor], ['máquina', m], ['chicote', fios]] as const)
        expect(maisPertoQue(peca, vidro, 5), `${nome} x vidro ${nivel}`).toBe(false)
    }
  }, 60_000)

  it('o chicote do circuito N passa por baixo do console com folga', () => {
    const console_ = daForma(interior.console_assoalho)
    expect(maisPertoQue(glb.get('chicote_N')!, console_, 5)).toBe(false)
  }, 60_000)
})

describe('roda de liga', () => {
  it('furação de 5 no PCD 114,3 na fase dos prisioneiros: o caminho do prisioneiro atravessa o disco livre', () => {
    for (const id of ['roda_diant_e', 'roda_tras_e']) {
      const p = porId.get(id)! as unknown as { geo: { pos: number[] }; pn_gm: string[]; pontos_fixacao: { tipo: string; pos: number[] }[] }
      expect(p.pn_gm, id).toEqual(['94657626', '94657625'])
      const furos = p.pontos_fixacao.filter((f) => f.tipo === 'porca')
      expect(furos).toHaveLength(5)
      for (const f of furos) {
        const [x, y] = [p.geo.pos[0] + f.pos[0], p.geo.pos[1] + f.pos[1]]
        expect(Math.hypot(f.pos[0], f.pos[1])).toBeCloseTo(57.15, 0)
        // uma reta no eixo do furo, do encosto da porca ao fundo do cubo, não encontra chapa
        const z = p.geo.pos[2]
        const eixo = [new Vector3(x + 0.3, y + 0.2, z - 33), new Vector3(x + 0.3, y + 0.2, z + 8)] as const
        expect(glb.get(id)!.filter(({ t }) => arestaCorta(eixo[0], eixo[1], t)), `${id} furo ${f.pos}`).toEqual([])
      }
    }
  }, 60_000)

  it('não toca a pinça, o tambor nem a caixa de roda: parada, no esterço máximo e nos extremos da suspensão', () => {
    const poses: [number, number, number][] = []
    for (const volante of [-VOLANTE_MAX, 0, VOLANTE_MAX])
      for (const k of [0, 1, 2]) poses.push([volante, k === 0 ? 0 : CURSO_DIANT[k - 1], k === 0 ? 0 : CURSO_TRAS[k - 1]])
    for (const l of ['e', 'd']) {
      for (const [volante, d, t] of poses) {
        const m = posesChassi(volante, { de: d, dd: d, te: t, td: t })
        const onde = `${l} volante ${volante} curso ${d}/${t}`
        for (const eixo of ['diant', 'tras']) {
          const roda = mover(glb.get(`roda_${eixo}_${l}`)!, m.get(`roda_${eixo}_${l}`))
          const freio = eixo === 'diant' ? `pinca_${l}` : `tambor_tras_${l}`
          expect(cruzamentos(roda, mover(glb.get(freio)!, m.get(freio))), `${freio} ${onde}`).toBe(0)
          expect(cruzamentos(roda, glb.get(`caixa_roda_${eixo}_${l}`)!), `caixa ${eixo} ${onde}`).toBe(0)
        }
      }
    }
  }, 60_000)
})
