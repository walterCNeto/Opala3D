import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { Vector3 } from 'three'
import { pecas } from '../src/data'
import { matrizDoGrupo } from '../src/interior_transf'
import { linhaPorId } from '../src/linhas'

// Acumulador do A/C na posição da foto do cofre (lado do passageiro, junto ao corta-fogo) e freio de mão com o pivô na frente.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T => JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T
type Lim = Record<string, { min: number[]; max: number[] }>
type Transf = { fonte: string; rot: { c: number[]; eixo: number[]; de: number; ate: number } }
type Prim = { p: string; a?: number[]; b?: number[]; r?: number }
const mec = ler<{ limites: Lim }>('data/mecanica20.json')
const interior = ler<{ formas: Record<string, { prims: Prim[]; anim: { alavanca: { transf: Transf[] } } }>; limites: Lim }>('data/interior.json')
const porId = new Map(pecas.map((p) => [p.id, p]))
const caixaGeo = (id: string) => {
  const g = porId.get(id)!.geo as { pos: number[]; dim: number[] }
  return { min: g.pos.map((c, i) => c - g.dim[i] / 2), max: g.pos.map((c, i) => c + g.dim[i] / 2) }
}
/** folga entre duas caixas alinhadas aos eixos (mm): negativa se se cruzam */
const folga = (a: { min: number[]; max: number[] }, b: { min: number[]; max: number[] }) =>
  Math.max(...[0, 1, 2].map((i) => Math.max(a.min[i] - b.max[i], b.min[i] - a.max[i])))

describe('acumulador do A/C na posição da foto', () => {
  const ac = mec.limites.acumulador_ac
  const centro = ac.min.map((v, i) => (v + ac.max[i]) / 2)
  const pos = (porId.get('acumulador_ac')!.geo as { pos: number[] }).pos

  it('do lado do passageiro, junto ao corta-fogo, entre a saída da caixa do evaporador e a bateria, de pé', () => {
    expect(centro[2]).toBeGreaterThan(0) // +z = direita = passageiro
    expect(ac.min[2]).toBeGreaterThan(0)
    const saida = mec.limites.caixa_evaporador_saida
    const bateria = caixaGeo('bateria')
    expect(ac.min[0]).toBeGreaterThan(saida.max[0])
    expect(ac.max[0]).toBeLessThan(bateria.min[0])
    const cortaFogo = caixaGeo('painel_corta_fogo')
    expect(ac.min[0] - cortaFogo.max[0]).toBeLessThan(300) // junto ao corta-fogo
    const dim = ac.max.map((v, i) => v - ac.min[i])
    expect(dim[1]).toBeGreaterThan(dim[0]) // mais alto que largo: de pé, como o cilindro da foto
    expect(dim[1]).toBeGreaterThan(dim[2])
    expect(Math.abs(pos[0] - centro[0])).toBeLessThan(1) // a caixa de geo acompanha a forma
    expect(Math.abs(pos[2] - centro[2])).toBeLessThan(1)
  })

  it('está na linha de sucção, entre o evaporador e o compressor; o tubo de orifício continua na linha de líquido', () => {
    const entra = linhaPorId.get('ac_succao_evaporador')!
    const sai = linhaPorId.get('ac_succao')!
    expect([entra.origem, entra.destino]).toEqual(['evaporador', 'acumulador_ac'])
    expect([sai.origem, sai.destino]).toEqual(['acumulador_ac', 'compressor_ar'])
    const liq = linhaPorId.get('ac_liquido_evaporador')!
    expect(liq.destino).toBe('evaporador')
    expect(liq.isenta).toContain('tubo_expansao')
    // as bocas: a entrada (x - 56) recebe a linha do evaporador, a saída (x + 56) leva ao compressor
    const lado = (p: number[]) => Math.hypot(p[0] - centro[0], p[2] - centro[2])
    expect(entra.pontos[entra.pontos.length - 1][0]).toBeLessThan(centro[0])
    expect(sai.pontos[0][0]).toBeGreaterThan(centro[0])
    expect(lado(entra.pontos[entra.pontos.length - 1])).toBeLessThan(70)
    expect(lado(sai.pontos[0])).toBeLessThan(70)
    expect(entra.pontos[0][0]).toBeLessThan(mec.limites.evaporador.max[0] + 20) // sai do evaporador
    expect(sai.pontos[sai.pontos.length - 1][0]).toBeGreaterThan(1500) // e vai ao compressor
  })

  it('folgas por envelope: bateria, caixa do evaporador, compressor e a linha de líquido', () => {
    for (const id of ['bateria', 'bandeja_bateria', 'compressor_ar']) expect(folga(ac, caixaGeo(id)), id).toBeGreaterThan(50)
    for (const id of ['caixa_evaporador_saida', 'caixa_evaporador_entrada', 'evaporador', 'tubo_expansao', 'motor_ventilador_evaporador'])
      expect(folga(ac, mec.limites[id]), id).toBeGreaterThan(10)
    // linha de líquido: distância do eixo vertical da lata aos segmentos, descontando o raio da lata e o da mangueira
    const liq = linhaPorId.get('ac_liquido_evaporador')!
    let menor = Infinity
    for (let i = 0; i + 1 < liq.pontos.length; i++)
      for (let k = 0; k <= 40; k++) {
        const q = liq.pontos[i].map((v, j) => v + ((liq.pontos[i + 1][j] - v) * k) / 40)
        const y = Math.min(Math.max(q[1], ac.min[1]), ac.max[1])
        menor = Math.min(menor, Math.hypot(q[0] - centro[0], q[1] - y, q[2] - centro[2]))
      }
    expect(menor - 38 - liq.diametro_mm / 2).toBeGreaterThan(15)
  })

  it('o compressor continua o do catálogo (malha com número GM), e não a cópia da foto', () => {
    const c = porId.get('compressor_ar')!
    expect(c.glb).toBeTruthy()
    expect(c.pn_gm?.length).toBeGreaterThan(0)
  })
})

describe('freio de mão: pivô na frente, manopla para trás, puxar = manopla sobe', () => {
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

  it('a manopla fica atrás do pivô, o pivô junto ao console, e puxado a manopla fica mais alta que solta', () => {
    expect(ponta(0).x).toBeLessThan(pivo[0] - 100)
    expect(ponta(1).x).toBeLessThan(pivo[0])
    expect(ponta(1).y).toBeGreaterThan(ponta(0).y + 50)
    const console_ = interior.limites.console_assoalho
    expect(pivo[0]).toBeLessThanOrEqual(console_.min[0]) // atrás do console
    expect(console_.min[0] - pivo[0]).toBeLessThan(60) // e colado nele
  })

  it('folgas por envelope: console e bancos, solta e puxada', () => {
    const env = interior.limites.alavanca_freio_estacionamento
    expect(folga(env, interior.limites.console_assoalho)).toBeGreaterThan(5)
    for (const f of [0, 1]) {
      const p = ponta(f)
      const caixa = { min: [p.x - 16, p.y - 16, -16], max: [p.x + 16, p.y + 16, 16] }
      expect(folga(caixa, interior.limites.banco_dianteiro_e), `f=${f}`).toBeGreaterThan(50)
      expect(folga(caixa, interior.limites.console_assoalho), `f=${f}`).toBeGreaterThan(5)
    }
  })
})
