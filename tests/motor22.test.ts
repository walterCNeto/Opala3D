import { describe, expect, it } from 'vitest'
import { pecas } from '../src/data'
import dados from '../data/mecanica20.json'
import { CONTEXTO_PARADO, fonteValida, valorFonte } from '../src/interior'
import { ORDEM_IGNICAO, faseDe, pressaoOleo } from '../src/motor'

const IDS = [
  'bomba_oleo', 'pescador_oleo', 'valvula_alivio_oleo', 'conexao_filtro_oleo', 'tubo_vareta_oleo', 'vareta_oleo', 'galerias_oleo',
  'junta_cabecote', 'junta_tampa_valvulas', 'junta_carter', 'junta_coletores', 'retentor_dianteiro', 'retentor_traseiro',
  'guias_valvulas', 'pratos_mola_valvula', 'travas_valvula', 'prisioneiros_balancim', 'porcas_balancim', 'valvula_pcv', 'mangueira_pcv',
]
type Forma = { prims: { g?: string }[]; anim?: Record<string, { transf?: { fonte: string }[] }> }
const formas = dados.formas as unknown as Record<string, Forma>
const em = (angulo: number) => ({ ...CONTEXTO_PARADO, angulo })

describe('motor por dentro (lote 23)', () => {
  it('lubrificação, vedação, cabeçote e ventilação existem, com forma e função, todas estimadas', () => {
    for (const id of IDS) {
      const p = pecas.find((x) => x.id === id)!
      expect(p, id).toBeDefined()
      expect(p.forma, id).toBe(id)
      expect(p.estimado, id).toBe(true)
      expect(p.funcao, id).toBeTruthy()
      expect(formas[id].prims.length, id).toBeGreaterThan(0)
    }
  })

  it('número GM só onde o catálogo dá um: a junta do cabeçote (dois números) fica sem', () => {
    const pn = (id: string) => pecas.find((x) => x.id === id)!.pn_gm
    expect(pn('junta_cabecote')).toBeUndefined()
    expect(pn('junta_carter')).toEqual(['94659037'])
    expect(pn('valvula_pcv')).toEqual(['52257694'])
    expect(pecas.find((x) => x.id === 'bomba_oleo')!.pontos_fixacao).toHaveLength(2)
  })

  it.each(['guias_valvulas', 'pratos_mola_valvula', 'travas_valvula'])('%s: doze, uma por válvula', (id) => {
    const grupos = formas[id].prims.map((p) => p.g).filter(Boolean)
    expect(formas[id].prims).toHaveLength(12)
    if (grupos.length) expect(new Set(grupos).size).toBe(12)
  })

  it('pratos e travas descem com a admissão na ordem 1-5-3-6-2-4', () => {
    for (const id of ['pratos_mola_valvula', 'travas_valvula'])
      for (const a of Object.values(formas[id].anim!)) for (const t of a.transf!) expect(fonteValida(t.fonte), t.fonte).toBe(true)
    // ângulo do pico de cada admissão dentro de um ciclo, a partir do PMS de explosão do cilindro 1
    const pico = (cil: number) => {
      let melhor = 0
      for (let a = 0; a < 720; a++) if (valorFonte(`valv_${cil}_adm`, em(a)) > valorFonte(`valv_${cil}_adm`, em(melhor))) melhor = a
      return melhor
    }
    const picos = [1, 2, 3, 4, 5, 6].map((cil) => ({ cil, a: (pico(cil) - pico(1) + 720) % 720 }))
    expect(picos.sort((x, y) => x.a - y.a).map((x) => x.cil)).toEqual(ORDEM_IGNICAO)
    for (const cil of ORDEM_IGNICAO) expect((pico(cil) - pico(1) + 720) % 720).toBe(faseDe(cil))
  })

  it('a bomba de óleo dá uma volta a cada duas do virabrequim', () => {
    expect(valorFonte('bomba_oleo', em(0))).toBe(0)
    expect(valorFonte('bomba_oleo', em(360))).toBeCloseTo(0.5)
    expect(fonteValida('bomba_oleo')).toBe(true)
  })

  it('pressão estimada: zero parado, cresce com o RPM e para na válvula reguladora', () => {
    expect(pressaoOleo(0)).toBe(0)
    expect(pressaoOleo(800)).toBeLessThan(pressaoOleo(2000))
    expect(pressaoOleo(5000)).toBe(pressaoOleo(4000))
    expect(pressaoOleo(5000)).toBe(2.8)
  })
})
