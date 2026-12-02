import { describe, expect, it } from 'vitest'
import { pecas, rawParts, rawCatalogo, problemasGeo, validar, expandirEspelhos, achatar } from '../src/data'

// ref_fig que o parts.json cita mas o catálogo ainda não tem (lacuna conhecida dos dados;
// remover da lista quando corrigido — o teste falha para qualquer outro caso).
const REF_FIG_PENDENTES = new Set(['filtro_ar', 'bomba_combustivel', 'coletor_admissao', 'coletor_escape'])

describe('dados', () => {
  it('ids únicos depois do espelhamento', () => {
    const ids = pecas.map((p) => p.id)
    const dup = ids.filter((id, i) => ids.indexOf(id) !== i)
    expect(dup).toEqual([])
  })

  it('espelhamento: _e gera _d com z invertido e nome com D final', () => {
    const e = pecas.find((p) => p.id === 'ponta_eixo_e')!
    const d = pecas.find((p) => p.id === 'ponta_eixo_d')!
    expect(d.geo.pos).toEqual([e.geo.pos[0], e.geo.pos[1], -e.geo.pos[2]])
    expect(d.nome).toBe(e.nome.replace(/E$/, 'D'))
    expect(d.sistema).toBe(e.sistema)
    // espelhar:false não gera cópia
    const sem = expandirEspelhos(achatar({ sistemas: [{ id: 's', nome: 'S', pecas: [{ id: 'x_e', nome: 'X E', espelhar: false, geo: e.geo }] }] }))
    expect(sem).toHaveLength(1)
  })

  it('todo ref_fig existe no catálogo', () => {
    const figs = new Set(rawCatalogo.figuras.map((f) => f.fig))
    const faltando = pecas
      .filter((p) => p.ref_fig && !figs.has(p.ref_fig) && !REF_FIG_PENDENTES.has(p.id))
      .map((p) => `${p.id} → ${p.ref_fig}`)
    expect(faltando).toEqual([])
  })

  it('toda geo válida', () => {
    const ruins = pecas.flatMap((p) => problemasGeo(p.geo).map((m) => `${p.id}: ${m}`))
    expect(ruins).toEqual([])
  })

  it('todo sistema não vazio', () => {
    const vazios = rawParts.sistemas.filter((s) => s.pecas.length === 0).map((s) => s.id)
    expect(vazios).toEqual([])
    for (const s of rawParts.sistemas) expect(pecas.some((p) => p.sistema === s.id)).toBe(true)
  })

  it('validar() não aponta erros', () => {
    expect(validar(rawParts, rawCatalogo).erros).toEqual([])
  })
})
