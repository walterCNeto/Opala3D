import { describe, expect, it } from 'vitest'
import { PECAS_DE_CARROCERIA, escondidaPorCarroceria, ehCarroceria, mostrarPeca, visivelPeloSistema } from '../src/carroceria'
import type { Carroceria } from '../src/carroceria'
import { pecas, sistemas } from '../src/data'
import { GRUPOS_FIXADOR } from '../src/fixadores'

const todosLigados = () => Object.fromEntries(sistemas.map((s) => [s.id, true]))
const semCarroceria = () => ({ ...todosLigados(), carroceria: false })
/** O mesmo teste que o Part faz: filtro de sistema e filtro da carroceria escolhida. */
const aVista = (p: (typeof pecas)[number], v: Record<string, boolean>, modo: Carroceria) => visivelPeloSistema(p, v) && !escondidaPorCarroceria(p, modo)

describe('esconder a carroceria', () => {
  for (const modo of ['propria', 'escaneada'] as const) {
    describe(`carroceria ${modo}`, () => {
      const v = semCarroceria()
      const visiveis = pecas.filter((p) => aVista(p, v, modo))

      it('nenhuma peça de painéis, acabamento externo, vidros, faróis ou lanternas fica à vista', () => {
        const sobra = visiveis.filter((p) => ehCarroceria(p) || p.sistema === 'carroceria' || p.sistema === 'acabamento' || p.id === 'monobloco')
        expect(sobra.map((p) => p.id)).toEqual([])
      })

      it('a carroceria é de fato esses sistemas, o monobloco e o que se prende a eles', () => {
        for (const id of ['monobloco', 'vidro_parabrisa', 'grade_radiador', 'para_choque_diant', 'farol_e', 'lanterna_tras_e'])
          expect(PECAS_DE_CARROCERIA.has(id), id).toBe(true)
        for (const p of pecas.filter((x) => x.sistema === 'carroceria' || x.sistema === 'acabamento')) expect(ehCarroceria(p), p.id).toBe(true)
      })

      it('mecânica, chassi e linhas continuam à vista', () => {
        for (const sis of ['motor', 'susp_diant', 'freios', 'transmissao', 'escapamento', 'rodas', 'direcao'])
          expect(visiveis.some((p) => p.sistema === sis), sis).toBe(true)
        expect(visiveis.find((p) => p.id === 'tanque')).toBeDefined()
        expect(visiveis.find((p) => p.id === 'travessa_diant')).toBeDefined()
        expect(visiveis.filter((p) => p.sistema === 'chicote').length).toBeGreaterThan(0)
      })

      it('os fixadores dos painéis e do acabamento somem com eles (só ficam os das peças à vista)', () => {
        const donos = new Set(GRUPOS_FIXADOR.flatMap((g) => g.entradas.map((e) => e.peca)))
        const dosPaineis = [...donos].filter(ehCarroceria)
        expect(dosPaineis.length).toBeGreaterThan(0)
        for (const p of dosPaineis) expect(aVista(p, v, modo), p.id).toBe(false)
        // e os fixadores das peças de mecânica não dependem dela
        expect([...donos].some((p) => aVista(p, v, modo))).toBe(true)
      })
    })
  }

  it('na lataria própria o interior continua à vista (as forrações são presas a painéis, mas não são carroceria)', () => {
    const v = semCarroceria()
    const interior = pecas.filter((p) => p.sistema === 'interior')
    expect(interior.length).toBeGreaterThan(0)
    for (const p of interior) expect(aVista(p, v, 'propria'), p.id).toBe(true)
  })

  it('com a carroceria ligada, tudo volta e os filtros dos próprios sistemas ainda valem', () => {
    const v = todosLigados()
    expect(aVista(pecas.find((p) => p.id === 'vidro_parabrisa')!, v, 'propria')).toBe(true)
    expect(aVista(pecas.find((p) => p.id === 'monobloco')!, v, 'escaneada')).toBe(true)
    v.acabamento = false
    expect(aVista(pecas.find((p) => p.id === 'vidro_parabrisa')!, v, 'propria')).toBe(false)
    expect(aVista(pecas.find((p) => p.id === 'farol_e')!, { ...v, acabamento: true, eletrica: false }, 'propria')).toBe(false)
  })

  it('mostrar uma peça de carroceria (ver no 3D, quiz) religa a carroceria; uma de mecânica não', () => {
    const v = semCarroceria()
    mostrarPeca(v, pecas.find((p) => p.id === 'farol_e')!)
    expect(v.carroceria).toBe(true)
    const w = semCarroceria()
    mostrarPeca(w, pecas.find((p) => p.id === 'cabecote')!)
    expect(w.carroceria).toBe(false)
  })
})
