import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { Box3 } from 'three'
import { describe, expect, it } from 'vitest'
import { cobertura, configuracao, corteDeChassi, ehFixador, situacao, type CatalogoGm, type Configuracao, type ItemGm } from '../src/catalogoGm'
import { TIPOS_FIXADOR, expandirEspelhos, achatar, pecas, problemasFixadores, rawParts, type Peca, type PontoFixacao } from '../src/data'
import {
  AFASTAMENTO_EXTRA,
  GRUPOS_FIXADOR,
  agruparFixadores,
  chaveMedida,
  dentroDoEnvelope,
  descricaoDoFixador,
  dimensoes,
  fatorDeAfastamento,
  geometriaFixador,
  lerRosca,
  nomeDaRosca,
  totalFixadores,
} from '../src/fixadores'
import { useFixadores } from '../src/useFixadores'
import { useStore } from '../src/store'

const raiz = fileURLToPath(new URL('..', import.meta.url))
// a transcrição do catálogo fica fora do git: sem ela (CI e build público), os testes que a leem pulam
const ler = <T,>(nome: string): T | undefined => (existsSync(`${raiz}data/${nome}`) ? (JSON.parse(readFileSync(`${raiz}data/${nome}`, 'utf-8')) as T) : undefined)
const catalogo = ler<CatalogoGm>('catalogo_gm.json')
const extracao = ler<{ fixadores: { rosca: string; pn: string | null }[] }>('fixadores_gm.json')?.fixadores
const itens = catalogo?.itens ?? []
const pontos = pecas.flatMap((p) => (p.pontos_fixacao ?? []).map((ponto, indice) => ({ p, ponto, indice })))
const POL = 25.4
const caixa = (tipo: PontoFixacao['tipo'], rosca: string, comprimento?: number) => {
  const g = geometriaFixador(tipo, rosca, comprimento)
  g.computeBoundingBox()
  return g.boundingBox as Box3
}

describe('dimensões por norma', () => {
  it('métrico ISO: M8 tem cabeça de 13 mm', () => {
    const d = dimensoes('M8', 19)
    expect(d).toMatchObject({ d: 8, chave: 13, alturaCabeca: 5.3, alturaPorca: 6.8, comprimento: 19, tabelada: true })
    expect(d.lisa).toEqual({ di: 8.4, de: 16, e: 1.6 })
    expect(d.pressao).toMatchObject({ di: 8.1, e: 2 })
    expect(d.flange).toMatchObject({ d: 17.9, chave: 13 })
    expect([6, 10, 12].map((n) => dimensoes(`M${n}`).chave)).toEqual([10, 16, 18])
  })

  it('polegada UNC: 3/8 tem cabeça de 9/16"', () => {
    const d = dimensoes('3/8', 25.4)
    expect(d.d).toBeCloseTo(9.525, 3)
    expect(d.chave).toBeCloseTo((9 / 16) * POL, 4)
    expect(d.alturaCabeca).toBeCloseTo((15 / 64) * POL, 4)
    expect(d.alturaPorca).toBeCloseTo((21 / 64) * POL, 4)
    expect(d.lisa.de).toBeCloseTo(0.812 * POL, 3)
    expect(['1/4', '5/16', '7/16', '1/2'].map((r) => dimensoes(r).chave / POL)).toEqual([7 / 16, 1 / 2, 5 / 8, 3 / 4].map((v) => expect.closeTo(v, 6)))
  })

  it('a cabeça cresce com o diâmetro e a arruela é maior que a cabeça do furo', () => {
    const roscas = ['M5', 'M6', 'M8', 'M10', 'M12', 'M14', 'M16', '1/4', '5/16', '3/8', '7/16', '1/2', '9/16', '5/8', '3/4']
    for (const r of roscas) {
      const d = dimensoes(r)
      expect(d.tabelada, r).toBe(true)
      expect(d.chave, r).toBeGreaterThan(d.d)
      expect(d.lisa.di, r).toBeGreaterThan(d.d)
      expect(d.lisa.de, r).toBeGreaterThan(d.lisa.di)
      expect(d.pressao.de, r).toBeGreaterThan(d.pressao.di)
      expect(d.alturaPorcaTrava, r).toBeGreaterThan(d.alturaPorca)
    }
    // o catálogo tem arruela "25/64": fora das tabelas, vale a proporção
    expect(dimensoes('25/64').tabelada).toBe(false)
    expect(dimensoes('25/64').lisa.de).toBeGreaterThan(dimensoes('25/64').d)
  })

  it('lê e nomeia a rosca', () => {
    expect(lerRosca('M10')).toEqual({ sistema: 'metrico', d: 10 })
    expect(lerRosca('3/8')?.sistema).toBe('polegada')
    expect(lerRosca('xyz')).toBeUndefined()
    expect(nomeDaRosca('3/8', 16)).toBe('3/8-16 UNC')
    expect(nomeDaRosca('3/8', 24)).toBe('3/8-24 UNF')
    expect(nomeDaRosca('M10', 1.5)).toBe('M10 × 1,5')
    expect(descricaoDoFixador({ tipo: 'parafuso_sextavado', rosca: 'M12', comprimento: 72 })).toBe('Parafuso sextavado M12 × 72 mm')
  })
})

describe('geometria procedural', () => {
  it('modela os oito tipos, em metros, com o assento em y = 0', () => {
    expect([...TIPOS_FIXADOR]).toHaveLength(8)
    for (const tipo of TIPOS_FIXADOR) {
      const g = geometriaFixador(tipo, 'M8', 20)
      expect(g.getAttribute('position').count, tipo).toBeGreaterThan(12)
      expect(g.getAttribute('normal').count, tipo).toBe(g.getAttribute('position').count)
      const c = caixa(tipo, 'M8', 20)
      expect(c.max.y, tipo).toBeGreaterThan(0)
      expect(c.max.y, tipo).toBeLessThan(0.03)
      expect(c.max.x - c.min.x, tipo).toBeLessThan(0.03)
    }
  })

  it('as cotas da geometria são as da norma', () => {
    const b = caixa('parafuso_sextavado', 'M8', 19)
    expect(b.max.y).toBeCloseTo(0.0053, 5) // cabeça de 5,3 mm
    expect(b.min.y).toBeCloseTo(-0.019, 5) // corpo de 19 mm
    expect(b.max.x - b.min.x).toBeCloseTo(0.013, 5) // entre faces: a chave
    expect(b.max.z - b.min.z).toBeCloseTo((2 * 0.013) / Math.sqrt(3), 5) // entre vértices: o diâmetro circunscrito
    const porca = caixa('porca', '3/8')
    expect(porca.max.y).toBeCloseTo(((21 / 64) * POL) / 1000, 5)
    const lisa = caixa('arruela_lisa', 'M8')
    expect(lisa.max.y).toBeCloseTo(0.0016, 5)
    expect(lisa.max.x).toBeCloseTo(0.008, 5)
    const flange = caixa('parafuso_flangeado', 'M8', 20)
    expect(flange.max.x).toBeCloseTo(0.00895, 4) // flange de 17,9 mm
    const prisioneiro = caixa('prisioneiro', 'M12', 50)
    expect(prisioneiro.min.y).toBeCloseTo(-0.02, 5)
    expect(prisioneiro.max.y).toBeCloseTo(0.03, 5)
  })

  it('a mesma medida compartilha a geometria', () => {
    expect(geometriaFixador('porca', 'M10')).toBe(geometriaFixador('porca', 'M10'))
    expect(geometriaFixador('porca', 'M10')).not.toBe(geometriaFixador('porca', 'M12'))
  })
})

describe('instâncias por tipo e medida', () => {
  it('um grupo por tipo+rosca+comprimento, com todos os pontos', () => {
    const chaves = pontos.map(({ ponto }) => chaveMedida(ponto))
    expect(GRUPOS_FIXADOR.map((g) => g.chave).sort()).toEqual([...new Set(chaves)].sort())
    expect(GRUPOS_FIXADOR.reduce((n, g) => n + g.entradas.length, 0)).toBe(pontos.length)
    expect(totalFixadores).toBe(pontos.length)
    for (const g of GRUPOS_FIXADOR) for (const e of g.entradas) expect(chaveMedida(e.ponto), g.chave).toBe(g.chave)
    expect(new Set(GRUPOS_FIXADOR.flatMap((g) => g.entradas.map((e) => e.ponto.tipo)))).toEqual(new Set(['parafuso_sextavado', 'parafuso_flangeado', 'porca', 'porca_trava', 'arruela_lisa', 'arruela_pressao', 'prisioneiro', 'presilha']))
  })

  it('há bem menos grupos (chamadas de desenho) que fixadores', () => {
    expect(totalFixadores).toBeGreaterThan(200)
    expect(GRUPOS_FIXADOR.length).toBeLessThan(totalFixadores / 3)
  })

  it('o agrupamento é só da lista de peças', () => {
    const [a, b] = pecas.filter((p) => p.pontos_fixacao).slice(0, 2)
    expect(agruparFixadores([a, b]).reduce((n, g) => n + g.entradas.length, 0)).toBe(a.pontos_fixacao!.length + b.pontos_fixacao!.length)
  })
})

describe('pontos de fixação', () => {
  it('todos válidos (tipo, rosca, normal, comprimento, números GM)', () => {
    expect(pecas.flatMap(problemasFixadores)).toEqual([])
    const ruim = { ...pecas.find((p) => p.pontos_fixacao)!, pontos_fixacao: [{ pos: [0, 0, 0], normal: [0, 2, 0], tipo: 'cola', rosca: 'M8' } as unknown as PontoFixacao] }
    expect(problemasFixadores(ruim)).toHaveLength(2)
  })

  it('ficam dentro do envelope da peça (a caixa da malha ou a forma de geo)', () => {
    // a _d é a _e espelhada (o envelope de geo não é espelhado): confere-se a _e
    const origem = pontos.filter(({ p }) => !(p.id.endsWith('_d') && pecas.some((x) => x.id === p.id.replace(/_d$/, '_e'))))
    const fora = origem.filter(({ p, ponto }) => !dentroDoEnvelope(p, ponto)).map(({ p, indice }) => `${p.id}[${indice}]`)
    expect(fora).toEqual([])
    // o teste não é vazio: um ponto longe cai fora
    const { p, ponto } = pontos[0]
    expect(dentroDoEnvelope(p, { ...ponto, pos: [5000, 0, 0] })).toBe(false)
  })

  it('a peça _d leva os pontos da _e espelhados em z', () => {
    const e = pecas.find((p) => p.id === 'roda_diant_e')!
    const d = pecas.find((p) => p.id === 'roda_diant_d')!
    expect(e.pontos_fixacao).toHaveLength(10) // 5 prisioneiros e 5 porcas
    expect(d.pontos_fixacao!.map((q) => [q.pos[0], q.pos[1], -q.pos[2]])).toEqual(e.pontos_fixacao!.map((q) => q.pos))
    expect(d.pontos_fixacao!.map((q) => q.normal[2])).toEqual(e.pontos_fixacao!.map((q) => -q.normal[2]))
    const sem = expandirEspelhos(achatar({ sistemas: [{ id: 's', nome: 'S', pecas: [{ id: 'x_e', nome: 'X E', geo: e.geo, pontos_fixacao: e.pontos_fixacao }] }] }))
    expect(sem[1].pontos_fixacao).toHaveLength(10)
  })

  it('a roda leva 5 prisioneiros e porcas no PCD de 114,3 mm, e o carro 20 porcas', () => {
    const rodas = pecas.filter((p) => /^roda_(diant|tras)_[ed]$/.test(p.id))
    expect(rodas).toHaveLength(4)
    for (const r of rodas) {
      const porcas = r.pontos_fixacao!.filter((q) => q.tipo === 'porca')
      expect(porcas, r.id).toHaveLength(5)
      for (const q of porcas) expect(Math.abs(Math.hypot(q.pos[0], q.pos[1]) - 57.15)).toBeLessThan(0.2) // posições com 0,1 mm
      expect(r.pontos_fixacao!.filter((q) => q.tipo === 'prisioneiro')).toHaveLength(5)
    }
    expect(pontos.filter(({ ponto }) => ponto.tipo === 'porca' && ponto.pns?.includes('02539276'))).toHaveLength(20)
  })

  it('os conjuntos pedidos têm fixadores', () => {
    const tem = (id: string) => expect(pecas.find((p) => p.id === id)?.pontos_fixacao?.length, id).toBeGreaterThan(0)
    for (const id of ['cabecote', 'tampa_valvulas', 'carter', 'coletor_admissao', 'coletor_escape', 'bomba_agua', 'volante_motor', 'disco_pressao', 'cambio', 'roda_diant_e', 'roda_tras_d', 'suporte_pinca_e', 'espelho_freio_d', 'bandeja_sup_e', 'bandeja_inf_d', 'amort_diant_e', 'bloco', 'travessa_diant']) tem(id)
    // cabeçote: grade de 2 fileiras por 7 colunas
    const cab = pecas.find((p) => p.id === 'cabecote')!.pontos_fixacao!
    expect(new Set(cab.map((q) => q.pos[2])).size).toBe(2)
    expect(new Set(cab.map((q) => q.pos[0])).size).toBe(7)
  })

  it('o ponto vem com a medida: o build público não tem fixadores_gm.json', () => {
    for (const { p, ponto } of pontos) {
      expect(lerRosca(ponto.rosca), `${p.id}: ${ponto.rosca}`).toBeDefined()
      if (['parafuso_sextavado', 'parafuso_flangeado', 'prisioneiro'].includes(ponto.tipo)) expect(ponto.comprimento, p.id).toBeGreaterThan(0)
    }
    // nem o app nem os dados leem a transcrição
    const fontes = readdirSync(`${raiz}src`).filter((f) => /\.tsx?$/.test(f))
    for (const f of fontes) expect(readFileSync(`${raiz}src/${f}`, 'utf-8'), f).not.toContain('fixadores_gm')
    expect(readFileSync(`${raiz}data/parts.json`, 'utf-8')).not.toContain('material da GM')
    // o que é estimado diz que é
    expect(pontos.some(({ ponto }) => ponto.estimado)).toBe(true)
    expect(pontos.some(({ ponto }) => !ponto.estimado)).toBe(true)
  })

  it.skipIf(!extracao)('a medida de um ponto não estimado é a da extração do catálogo', () => {
    const roscas = new Map<string, Set<string>>()
    for (const f of extracao!) if (f.pn) roscas.set(f.pn, (roscas.get(f.pn) ?? new Set()).add(f.rosca))
    const conferidos = pontos.filter(({ ponto }) => !ponto.estimado && ponto.pns?.some((n) => roscas.has(n)))
    expect(conferidos.length).toBeGreaterThan(20)
    for (const { p, ponto } of conferidos) expect(ponto.pns!.some((n) => roscas.get(n)?.has(ponto.rosca)), `${p.id} ${ponto.rosca}`).toBe(true)
  })
})

describe('quantidade igual à do catálogo', () => {
  const aplicam = itens.filter((i) => ehFixador(i) && i.classe === 'modelavel' && situacao(i) === 'aplica')
  const porGrupo = new Map<string, number>()
  for (const { ponto } of pontos) if (ponto.pns) porGrupo.set(ponto.pns.join(','), (porGrupo.get(ponto.pns.join(',')) ?? 0) + 1)

  it.skipIf(!catalogo)('todo número GM dos pontos é de um fixador modelável que aplica ao carro', () => {
    const validos = new Set(aplicam.map((i) => i.pn))
    for (const { p, ponto } of pontos) for (const n of ponto.pns ?? []) expect(validos.has(n), `${p.id}: ${n}`).toBe(true)
  })

  it.skipIf(!catalogo)('cada grupo de números leva tantos pontos quanto a "qtd" do item (os "AN" não têm contagem)', () => {
    expect(porGrupo.size).toBeGreaterThan(40)
    const divergentes: string[] = []
    let conferidos = 0
    for (const [chave, n] of porGrupo) {
      const qtds = aplicam.filter((i) => chave.split(',').includes(i.pn!)).map((i) => i.qtd)
      const numerica = qtds.filter((q): q is number => typeof q === 'number')
      if (!numerica.length) continue // "AN": conforme necessário
      conferidos++
      if (Math.max(...numerica) !== n) divergentes.push(`${chave}: catálogo ${Math.max(...numerica)}, pontos ${n}`)
    }
    expect(conferidos).toBeGreaterThan(40)
    expect(divergentes).toEqual([])
  })
})

describe('cobertura de fixadores', () => {
  const linha = (campos: Partial<ItemGm>) => ({ secao: '', ano_ini: 1989, ano_fim: 1992, modelos: null, rpo_inclui: [], rpo_exclui: [], corte: [], classe: 'modelavel', ...campos }) as ItemGm

  it('o fixador conta como coberto quando o item tem ao menos um ponto instanciado', () => {
    const lista = [linha({ pn: 'AAAAAAAA', descricao: 'PARAFUSO M6' }), linha({ pn: 'BBBBBBBB', descricao: 'PORCA M6' }), linha({ pn: 'CCCCCCCC', descricao: 'PEÇA' })]
    const mesmoNumero = [{ pn_gm: ['CCCCCCCC'], pontos_fixacao: [{ pns: ['AAAAAAAA', 'ZZZZZZZZ'] }, { pns: ['AAAAAAAA'] }] }]
    const c = cobertura(lista, mesmoNumero)
    expect(c.fixadores).toEqual({ ligados: 1, total: 2 }) // dois pontos do mesmo item contam uma vez
    expect(c.pecas).toEqual({ ligados: 1, total: 1 })
    // o número de uma peça (pn_gm) não cobre um fixador, nem o de um ponto cobre uma peça
    expect(cobertura(lista, [{ pn_gm: ['AAAAAAAA'] }]).fixadores.ligados).toBe(0)
    expect(cobertura(lista, [{ pontos_fixacao: [{ pns: ['CCCCCCCC'] }] }]).pecas.ligados).toBe(0)
  })

  it.skipIf(!catalogo)('no catálogo real, a cobertura de fixadores sobe e usa três casas', () => {
    const c = cobertura(itens, pecas)
    const semPontos = cobertura(itens, pecas.map(({ pn_gm }) => ({ pn_gm })))
    expect(semPontos.fixadores.ligados).toBe(0)
    expect(c.fixadores.total).toBe(semPontos.fixadores.total)
    expect(c.fixadores.ligados).toBeGreaterThan(60)
    expect(c.pecas).toEqual(semPontos.pecas)
    const pct = `${((100 * c.fixadores.ligados) / c.fixadores.total).toLocaleString('pt-BR', { minimumFractionDigits: 3, maximumFractionDigits: 3 })}%`
    expect(pct).toMatch(/^\d+,\d{3}%$/)
  })
})

describe('desmontagem e filtro', () => {
  it('o fixador se afasta um pouco além da peça, até um limite', () => {
    expect(fatorDeAfastamento(0)).toBe(0)
    expect(fatorDeAfastamento(0.06)).toBeCloseTo(0.5, 5)
    expect(fatorDeAfastamento(5)).toBe(1)
    expect(fatorDeAfastamento(-1)).toBe(0)
    expect(AFASTAMENTO_EXTRA).toBeGreaterThan(0)
    expect(AFASTAMENTO_EXTRA).toBeLessThan(0.1)
  })

  it('"esconder fixadores" tira a seleção; escolher uma peça tira a do fixador', () => {
    const f = useFixadores.getState()
    f.selecionar({ peca: 'cabecote', indice: 0 })
    expect(useFixadores.getState().selecionado).toEqual({ peca: 'cabecote', indice: 0 })
    expect(useStore.getState().selecionada).toBeNull()
    useStore.getState().selecionar('bloco')
    expect(useFixadores.getState().selecionado).toBeNull()
    f.selecionar({ peca: 'cabecote', indice: 0 })
    f.setEsconder(true)
    expect(useFixadores.getState()).toMatchObject({ esconder: true, selecionado: null })
    f.setEsconder(false)
    useStore.getState().selecionar(null)
  })

  it('o parts.json declara os pontos só nas peças que existem', () => {
    const ids = new Set(rawParts.sistemas.flatMap((s) => s.pecas.map((p) => p.id)))
    for (const p of pecas as Peca[]) if (p.pontos_fixacao) expect(ids.has(p.id) || ids.has(p.id.replace(/_d$/, '_e')), p.id).toBe(true)
  })
})

describe('regra do corte de chassi de 5 dígitos', () => {
  // sequenciais fictícios: o do carro fica fora do repositório
  const linha = (corte: string) => ({ secao: '', ano_ini: 1989, ano_fim: 1992, modelos: null, rpo_inclui: [], rpo_exclui: [], corte: [corte] }) as unknown as ItemGm
  const cfg = (chassi_sequencial: number): Configuracao => ({ ...configuracao, chassi_sequencial })

  it('A/P-11677 aplica quando o sequencial cumpre as duas leituras (n e n*10)', () => {
    expect(corteDeChassi('A/P-11677', linha('A/P-11677'), cfg(150000))).toBe(true)
    expect(situacao(linha('A/P-11677'), cfg(150000))).toBe('aplica')
    // só uma das leituras cumprida: segue a verificar
    expect(situacao(linha('A/P-11677'), cfg(50000))).toBe('verificar')
    expect(situacao(linha('A/P-11677'), cfg(5000))).toBe('nao')
  })

  it('liga a lanterna traseira R69 (52257025/6)', () => {
    expect(pecas.find((p) => p.id === 'lanterna_tras_e')!.pn_gm).toEqual(['52257025'])
    expect(pecas.find((p) => p.id === 'lanterna_tras_d')!.pn_gm).toEqual(['52257026'])
  })
})
