// Linhas sem cruzamento: folga por malha (não por caixa) e pelo raio externo, amostrada a cada 5 mm (tools/folga_linhas.ts).
import { Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { linhaPorId, linhas } from '../src/linhas'
import {
  MARGEM_MM,
  Malha,
  PASSO_MM,
  amostrar,
  casosExtremos,
  feixes,
  juntas,
  malhasDoCarro,
  naPose,
  obstaculos,
  passagensDe,
  toquesEmPecas,
  toquesEntreLinhas,
  type Obstaculo,
  type Toque,
} from '../tools/folga_linhas'

const casos = casosExtremos()
const texto = (t: Toque) => `${t.linha} x ${t.outra}: ${t.folgaMm.toFixed(1)} mm em ${t.ponto}`
let malhas: Malha[]
let repouso: Obstaculo[]
let varridos: Obstaculo[]

beforeAll(async () => {
  malhas = await malhasDoCarro()
  repouso = obstaculos(malhas, [])
  varridos = obstaculos(malhas, casos)
}, 120_000)

describe('folga das linhas por malha e raio', () => {
  it('as amostras têm no máximo 5 mm de passo', () => {
    expect(PASSO_MM).toBe(5)
    for (const l of linhas) {
      const a = amostrar(l)
      for (let k = 1; k < a.p.length; k++) expect(a.p[k].distanceTo(a.p[k - 1]), l.id).toBeLessThanOrEqual(PASSO_MM + 0.3)
    }
  })

  it(`nenhuma linha chega a menos de raio + ${MARGEM_MM} mm da malha de uma peça (as peças móveis em todo o volume varrido)`, () => {
    const ruins = linhas.filter((l) => !l.segue).flatMap((l) => toquesEmPecas(amostrar(l), varridos).map(texto))
    expect(ruins).toEqual([])
  }, 120_000)

  it('as linhas que acompanham a suspensão não encostam em nada, paradas e em cada pose extrema de curso e volante', () => {
    const seguem = linhas.filter((l) => l.segue)
    expect(seguem.length).toBe(7)
    const ruins = seguem.flatMap((l) => toquesEmPecas(amostrar(l), repouso).map(texto))
    for (const c of casos) {
      const nasPoses = naPose(obstaculos(malhas, [c]))
      for (const l of seguem) ruins.push(...toquesEmPecas(amostrar(l, c.poses), nasPoses).map((t) => `${c.nome}: ${texto(t)}`))
    }
    expect(ruins).toEqual([])
  }, 180_000)

  it(`nenhuma linha chega a menos de raio1 + raio2 + ${MARGEM_MM} mm de outra, fora do feixe declarado (chicotes inclusive)`, () => {
    expect(toquesEntreLinhas(linhas.map((l) => amostrar(l))).map(texto)).toEqual([])
  }, 60_000)

  it('nas poses extremas também não se cruzam', () => {
    const ruins = casos.flatMap((c) => toquesEntreLinhas(linhas.map((l) => amostrar(l, c.poses))).filter((t) => [t.linha, t.outra].some((id) => linhaPorId.get(id)!.segue)).map((t) => `${c.nome}: ${texto(t)}`))
    expect(ruins).toEqual([])
  }, 180_000)

  it('o teste enxerga uma invasão: uma linha enfiada no bloco é pega', () => {
    const l = { ...linhaPorId.get('vacuo_servo')!, id: 'teste', presilhas: [], passagens: [], pontos: [[900, 500, -100], [1000, 500, 0], [1100, 500, 100]] as [number, number, number][] }
    expect(toquesEmPecas(amostrar(l), repouso).some((t) => t.outra === 'bloco')).toBe(true)
  })

  it('o teste enxerga duas linhas cruzadas sem feixe', () => {
    const base = linhaPorId.get('vacuo_servo')!
    const a = { ...base, id: 'a', pontos: [[0, 2000, -100], [0, 2000, 100]] as [number, number, number][] }
    const b = { ...base, id: 'b', pontos: [[-100, 2008, 0], [100, 2008, 0]] as [number, number, number][] }
    expect(toquesEntreLinhas([amostrar(a), amostrar(b)]).length).toBe(1)
    const juntos = [{ id: 'f', nome: 'f', linhas: ['a', 'b'], raio_mm: 40, trecho: [[0, 2000, -30], [0, 2000, 30]] as [number, number, number][] }]
    expect(juntas('a', new Vector3(0, 2000, 0), 'b', new Vector3(0, 2008, 0), juntos)).toBe(true)
  })
})

describe('isenções declaradas em linhas.json', () => {
  it('não sobra isenção por caixa', () => {
    for (const l of linhas) expect([l.isenta, l.pontas_em], l.id).toEqual([undefined, undefined])
  })

  it('cada passagem tem peça, ponto, raio e motivo; cada feixe liga linhas que existem', () => {
    const ids = new Set(malhas.map((m) => m.id))
    for (const l of linhas)
      for (const p of passagensDe(l)) {
        expect(ids.has(p.peca), `${l.id}: ${p.peca}`).toBe(true)
        expect(p.raio_mm, `${l.id}: ${p.peca}`).toBeLessThanOrEqual(160)
        expect(p.motivo.length, `${l.id}: ${p.peca}`).toBeGreaterThan(20)
      }
    for (const f of feixes) {
      expect(f.linhas.length, f.id).toBeGreaterThanOrEqual(2)
      for (const id of f.linhas) expect(linhaPorId.has(id), `${f.id}: ${id}`).toBe(true)
      // só o chicote principal e os dois cabos do freio de estacionamento correm presos juntos
      expect(f.linhas.every((id) => id.startsWith('chicote_')) || f.linhas.every((id) => id.startsWith('cabo_estac_')), f.id).toBe(true)
    }
  })
})
