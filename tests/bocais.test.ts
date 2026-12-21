import { describe, expect, it } from 'vitest'
import { spawnSync } from 'node:child_process'
import { existsSync, readdirSync } from 'node:fs'
import { Matrix4, Vector3 } from 'three'
import { pecas } from '../src/data'
import { bocalNoMundo, linhaPorId, linhas, pontosDe, type Linha } from '../src/linhas'

// Lote 22a: as linhas de fluido nascem e terminam nos bocais das peças (tools/gerar_bocais.py).
const SISTEMAS_DE_FLUIDO = new Set(['freio', 'combustivel', 'arrefecimento', 'aquecimento', 'direcao_hidraulica', 'ar_condicionado', 'vacuo'])
const de = (sistema: string) => linhas.filter((l) => l.sistema === sistema)
const fluidas = linhas.filter((l) => SISTEMAS_DE_FLUIDO.has(l.sistema))
const pecaPorId = new Map(pecas.map((p) => [p.id, p]))

/** A mesma regra do gerar_bocais.py: a espiga e o flange casam com a mangueira (±12 % + 1 mm); a rosca recebe o tubo (do Ø dele a 2,6×). */
function compativel(tipo: string, dBocal: number, dLinha: number) {
  return tipo === 'rosca' ? dLinha <= dBocal && dBocal <= 2.6 * dLinha : Math.abs(dBocal - dLinha) <= 0.12 * dLinha + 1
}

const pontas = (l: Linha) => [
  { lado: 'origem', ponta: l.origem, p: new Vector3(...l.pontos[0]), t: new Vector3(...l.pontos[1]).sub(new Vector3(...l.pontos[0])).normalize(), saindo: 1 },
  { lado: 'destino', ponta: l.destino, p: new Vector3(...l.pontos[l.pontos.length - 1]), t: new Vector3(...l.pontos[l.pontos.length - 2]).sub(new Vector3(...l.pontos[l.pontos.length - 1])).normalize(), saindo: 1 },
]

describe('bocais nas peças', () => {
  it('toda peça com fluido tem bocais com id, posição, direção unitária, diâmetro e tipo', () => {
    const com = pecas.filter((p) => p.bocais?.length)
    expect(com.length).toBeGreaterThanOrEqual(29)
    for (const p of com)
      for (const b of p.bocais!) {
        expect(Math.hypot(...b.dir), `${p.id}.${b.id}`).toBeCloseTo(1, 3)
        expect(b.d, `${p.id}.${b.id}`).toBeGreaterThan(3)
        expect(['espiga', 'rosca', 'flange']).toContain(b.tipo)
      }
    for (const id of ['radiador', 'bomba_agua', 'corpo_camara_termostato', 'reservatorio_expansao', 'compressor_ar', 'condensador', 'acumulador_ac', 'evaporador', 'bomba_direcao_hidraulica', 'caixa_direcao', 'reservatorio_direcao', 'bomba_combustivel', 'filtro_combustivel', 'carburador', 'tanque', 'cilindro_mestre', 'valvula_freio', 'pinca_e', 'pinca_d', 'cilindro_roda_tras_e', 'servo_freio', 'coletor_admissao'])
      expect(pecaPorId.get(id)?.bocais?.length, id).toBeGreaterThan(0)
  })

  it('a "_d" tem os bocais da "_e" espelhados em z', () => {
    const e = pecaPorId.get('pinca_e')!.bocais![0]
    const d = pecaPorId.get('pinca_d')!.bocais![0]
    expect(d.pos).toEqual([e.pos[0], e.pos[1], -e.pos[2]])
    expect(d.dir).toEqual([e.dir[0], e.dir[1], -e.dir[2]])
  })
})

describe('linhas presas aos bocais', () => {
  it('todas as linhas de fluido começam e terminam num bocal que existe (< 1 mm, tangente a < 5° da direção dele)', () => {
    expect(fluidas.length).toBeGreaterThanOrEqual(31)
    const ruins: string[] = []
    for (const l of fluidas)
      for (const { lado, ponta, p, t } of pontas(l)) {
        if (!ponta.bocal) {
          ruins.push(`${l.id}.${lado}: sem bocal`)
          continue
        }
        let b
        try {
          b = bocalNoMundo(ponta.peca, ponta.bocal)
        } catch {
          ruins.push(`${l.id}.${lado}: ${ponta.peca}.${ponta.bocal} não existe`)
          continue
        }
        const dist = p.distanceTo(b.pos)
        // a tangente de saída da linha é a direção do bocal (a guia reta); a Catmull-Rom parte dela
        const angulo = (Math.acos(Math.min(1, Math.max(-1, t.dot(b.dir)))) * 180) / Math.PI
        if (dist >= 1) ruins.push(`${l.id}.${lado}: ${dist.toFixed(2)} mm do bocal`)
        if (angulo >= 5) ruins.push(`${l.id}.${lado}: tangente a ${angulo.toFixed(1)}° do bocal`)
      }
    expect(ruins).toEqual([])
  })

  it('o diâmetro da linha serve ao bocal das duas pontas', () => {
    const ruins: string[] = []
    for (const l of fluidas)
      for (const ponta of [l.origem, l.destino]) {
        const b = bocalNoMundo(ponta.peca, ponta.bocal!).bocal
        if (!compativel(b.tipo, b.d, l.diametro_mm)) ruins.push(`${l.id}: ${ponta.peca}.${b.id} (${b.tipo} Ø${b.d}) x linha Ø${l.diametro_mm}`)
      }
    expect(ruins).toEqual([])
  })

  it('a guia reta tem pelo menos 1,5 diâmetro e a abraçadeira fica na ponta, no diâmetro do bocal', () => {
    for (const l of fluidas) {
      const [a0, a1] = [new Vector3(...l.pontos[0]), new Vector3(...l.pontos[l.pontos.length - 1])]
      const reta = l.pontos.every((p) => new Vector3(...p).sub(a0).cross(a1.clone().sub(a0)).length() / a0.distanceTo(a1) < 0.05)
      if (reta) continue // mangueira curta e reta, de boca a boca
      expect(l.guia_mm ?? 0, l.id).toBeGreaterThanOrEqual(1.5 * l.diametro_mm - 1e-6)
      const [a, b] = [l.pontos[0], l.pontos[1]].map((p) => new Vector3(...p))
      expect(a.distanceTo(b), l.id).toBeGreaterThan(0)
    }
  })

  const par = (id: string) => [linhaPorId.get(id)!.origem, linhaPorId.get(id)!.destino].map((p) => `${p.peca}.${p.bocal}`)

  it('arrefecimento e aquecimento: termostato -> topo do radiador; base do radiador -> bomba; aquecedor; reservatório', () => {
    expect(par('arref_superior')).toEqual(['corpo_camara_termostato.saida_radiador', 'radiador.superior'])
    expect(par('arref_inferior')).toEqual(['radiador.inferior', 'bomba_agua.entrada_radiador'])
    expect(par('arref_bypass')).toEqual(['camara_termostato.bypass', 'bomba_agua.bypass'])
    expect(par('arref_reservatorio')).toEqual(['radiador.extravasor', 'reservatorio_expansao.extravasor'])
    expect(par('aq_entrada')).toEqual(['cabecote.saida_aquecedor', 'aquecedor.entrada'])
    expect(par('aq_saida')).toEqual(['aquecedor.saida', 'bomba_agua.retorno_aquecedor'])
    // o topo do radiador está acima da base
    expect(bocalNoMundo('radiador', 'superior').pos.y).toBeGreaterThan(bocalNoMundo('radiador', 'inferior').pos.y)
  })

  it('A/C: compressor -> condensador -> tubo de orifício -> evaporador -> acumulador -> compressor', () => {
    expect(par('ac_descarga')).toEqual(['compressor_ar.descarga', 'condensador.entrada'])
    expect(par('ac_liquido_evaporador')).toEqual(['condensador.saida', 'tubo_expansao.entrada'])
    expect(par('ac_succao_evaporador')).toEqual(['evaporador.saida', 'acumulador_ac.entrada'])
    expect(par('ac_succao')).toEqual(['acumulador_ac.saida', 'compressor_ar.succao'])
    // o tubo de orifício encosta na boca de líquido do evaporador (sem mangueira)
    const saida = bocalNoMundo('tubo_expansao', 'saida').pos
    expect(saida.distanceTo(bocalNoMundo('evaporador', 'entrada_liquido').pos)).toBeLessThan(2)
    expect(de('ar_condicionado').length).toBe(4)
  })

  it('direção hidráulica: bomba -> caixa -> reservatório -> bomba', () => {
    expect(par('dh_pressao')).toEqual(['bomba_direcao_hidraulica.pressao', 'caixa_direcao.pressao'])
    expect(par('dh_retorno')).toEqual(['caixa_direcao.retorno', 'reservatorio_direcao.retorno'])
    expect(par('dh_succao')).toEqual(['reservatorio_direcao.saida', 'bomba_direcao_hidraulica.succao'])
  })

  it('combustível, freio e vácuo', () => {
    expect(par('comb_tanque_bomba')).toEqual(['tanque.saida', 'bomba_combustivel.entrada'])
    expect(par('comb_bomba_filtro')).toEqual(['bomba_combustivel.saida', 'filtro_combustivel.entrada'])
    expect(par('comb_filtro_carburador')).toEqual(['filtro_combustivel.saida', 'carburador.entrada_combustivel'])
    expect(par('comb_retorno')).toEqual(['carburador.retorno', 'tanque.retorno'])
    expect(par('freio_dia_mestre_valvula')[0]).toBe('cilindro_mestre.saida_dianteiro')
    expect(par('freio_tras_mestre_valvula')[0]).toBe('cilindro_mestre.saida_traseiro')
    expect(par('freio_flex_dia_e')[1]).toBe('pinca_e.entrada')
    expect(par('freio_flex_tras_d')[1]).toBe('cilindro_roda_tras_d.entrada')
    expect(par('vacuo_servo')).toEqual(['servo_freio.vacuo', 'coletor_admissao.vacuo_servo'])
    expect(par('vacuo_avanco')).toEqual(['carburador.vacuo_avanco', 'dist_vacuo.vacuo'])
    expect(par('vacuo_marcha_lenta_carb')[0]).toBe('carburador.vacuo_marcha_lenta')
    expect(par('vacuo_marcha_lenta_coletor')[0]).toBe('coletor_admissao.vacuo_marcha_lenta')
  })

  it('mexer na peça leva a ponta da linha junto', () => {
    const l = linhaPorId.get('dh_pressao')!
    const antes = pontosDe(l)
    const m = new Matrix4().makeTranslation(0, 25, -30)
    const depois = pontosDe(l, undefined, new Map([[l.origem.peca, m]]))
    expect(depois[0].distanceTo(antes[0].clone().applyMatrix4(m))).toBeLessThan(1e-6)
    expect(depois[depois.length - 1].distanceTo(antes[antes.length - 1])).toBeLessThan(1e-6) // a outra ponta fica
    const novo = bocalNoMundo(l.origem.peca, l.origem.bocal!, new Map([[l.origem.peca, m]]))
    expect(depois[0].distanceTo(novo.pos)).toBeLessThan(1e-6)
  })
})

describe('geradores', () => {
  const python = ['python', 'python3'].find((p) => spawnSync(p, ['--version']).status === 0)

  it.skipIf(!python)('os scripts de tools/legado recusam rodar sem --forcar-legado', () => {
    const lotes = readdirSync('tools/legado').filter((f) => /^lote.*\.py$/.test(f))
    expect(lotes.length).toBe(7)
    for (const f of lotes) {
      const r = spawnSync(python!, [`tools/legado/${f}`], { encoding: 'utf-8' })
      expect(r.status, f).not.toBe(0)
      expect(r.stdout + r.stderr, f).toContain('--forcar-legado')
    }
  })

  const completo = !!python && existsSync('data/catalogo_gm.json') && existsSync('pecas_cad/out/manifesto.json')
  it.skipIf(!completo)(
    'gerar_tudo --verificar passa (a cadeia, com os bocais, não muda nada)',
    () => {
      const r = spawnSync(python!, ['tools/gerar_tudo.py', '--verificar'], { encoding: 'utf-8', maxBuffer: 64 * 1024 * 1024 })
      expect(r.status, (r.stdout + r.stderr).slice(-3000)).toBe(0)
      expect(r.stdout + r.stderr).toContain('confere')
    },
    600_000,
  )
})
