import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { avisoSemCatalogo, cobertura, configuracao, corteDeMotor, ehFixador, linhasDaPeca, percentual, situacao, type CatalogoGm, type Configuracao, type ItemGm } from '../src/catalogoGm'
import { pecas } from '../src/data'

const raiz = fileURLToPath(new URL('..', import.meta.url))
// a transcrição do catálogo fica fora do git: sem ela (CI), os testes que a leem pulam
const ler = <T,>(nome: string): T | undefined => (existsSync(`${raiz}data/${nome}`) ? (JSON.parse(readFileSync(`${raiz}data/${nome}`, 'utf-8')) as T) : undefined)
const catalogo = ler<CatalogoGm>('catalogo_gm.json')
const fixadores = ler<{ fixadores: { rosca: string; comprimento: number | null; pagina_pdf: number; pn: string | null; descricao: string }[] }>('fixadores_gm.json')?.fixadores
const privada = ler<Partial<Configuracao>>('configuracao_privada.json')
const doCarro: Configuracao = { ...configuracao, ...privada }
const itens = catalogo?.itens ?? []
const linha = (campos: Partial<ItemGm>) => ({ secao: '', ano_ini: 1989, ano_fim: 1992, modelos: null, rpo_inclui: [], rpo_exclui: [], corte: [], ...campos }) as ItemGm
const opcoes = catalogo?.opcoes ?? {}
const python = ['python', 'python3'].find((p) => spawnSync(p, ['--version']).status === 0)

/** Chama as regras do importador (sem pymupdf nem o PDF). */
function regras(entrada: object) {
  return JSON.parse(
    execFileSync(python!, [`${raiz}tools/catalogo_regras.py`], { input: JSON.stringify(entrada), encoding: 'utf-8', maxBuffer: 1 << 26, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }),
  )
}

describe('importação do catálogo GM', () => {
  it.skipIf(!catalogo)('lê as opções e as linhas', () => {
    expect(opcoes.L30).toBe('Motor - 6 cil. - 4,1l (250) álcool')
    expect(opcoes.L22).toContain('gas.')
    expect(opcoes.MY6).toBe('Transmissão manual - 4 vel.')
    expect(itens.length).toBeGreaterThan(9000)
    for (const i of itens) {
      expect(i.descricao).not.toBe('')
      if (i.pn) expect(i.pn).toMatch(/^[0-9A-Z]{8}$/)
    }
  })

  it.skipIf(!catalogo)('faixa de anos invertida no catálogo nunca é dada como certa', () => {
    const invertidas = itens.filter((i) => i.ano_ini > i.ano_fim)
    expect(invertidas.length).toBeGreaterThan(0)
    for (const i of invertidas) expect(situacao(i)).not.toBe('aplica')
  })

  it.skipIf(!catalogo)('uma linha conhecida sai inteira', () => {
    expect(itens.find((i) => i.pn === '00179849' && i.secao === 'Montagem dianteira do motor')).toMatchObject({
      pagina_pdf: 3, figura: 2, item: 2, ano_ini: 1969, ano_fim: 1992, modelos: 'NPQR15/69/87',
      rpo_inclui: [['LW6', 'LX5', 'LX6']], pn_entre_parenteses: true, qtd: 1, substituta: null, nls: true,
    })
  })

  it.skipIf(!python)('o parser de medidas entende polegada e métrico', () => {
    const [a, b, c, d, e] = regras({
      cfg: configuracao,
      medidas: ['PARAFUSO 3/8-16X1.1/2', 'PARAFUSO M12 x 72 do coxim no adaptador', 'PARAFUSO 3/8 -16X1. 1/2 do suporte', 'ARRUELA 3/8 dentada', 'PARAFUSO do prendedor'],
    }).medidas
    expect(a).toMatchObject({ tipo: 'parafuso', rosca: '3/8', passo: 16, comprimento: 1.5, unidade: 'pol' })
    expect(b).toMatchObject({ rosca: 'M12', passo: null, comprimento: 72, unidade: 'mm' })
    expect(c).toMatchObject({ rosca: '3/8', passo: 16, comprimento: 1.5 })
    expect(d).toMatchObject({ tipo: 'arruela', rosca: '3/8', comprimento: null })
    expect(e).toBeNull()
  })

  it.skipIf(!python)('o número depois do X que é passo padrão do diâmetro vira passo', () => {
    const [a, b, c] = regras({ cfg: configuracao, medidas: ['PARAFUSO M12X15 da roda', 'PARAFUSO M8X125 do suporte', 'PARAFUSO M8X15 do suporte'] }).medidas
    expect(a).toMatchObject({ rosca: 'M12', passo: 1.5, comprimento: null })
    expect(b).toMatchObject({ rosca: 'M8', passo: 1.25, comprimento: null })
    expect(c).toMatchObject({ rosca: 'M8', passo: null, comprimento: 15 })
  })

  it.skipIf(!python)('o parser de aplicação separa modelos, opções e corte', () => {
    const [a] = regras({ cfg: configuracao, aplicacoes: [['NPQR15/69/87 +LX7/L22/L30', '+LX5/LX6 -C64 A/P-107190']] }).aplicacoes
    expect(a).toEqual({ modelos: 'NPQR15/69/87', rpo_inclui: [['LX7', 'L22', 'L30', 'LX5', 'LX6']], rpo_exclui: ['C64'], corte: ['A/P-107190'] })
  })

  it.skipIf(!catalogo || !fixadores)('os fixadores com medida apontam para linhas do catálogo', () => {
    expect(fixadores!.length).toBeGreaterThan(100)
    expect(fixadores).toContainEqual(expect.objectContaining({ rosca: 'M12', comprimento: 72 }))
    const linhas = new Set(itens.map((i) => `${i.pagina_pdf}|${i.pn}|${i.descricao}`))
    for (const f of fixadores!) expect(linhas.has(`${f.pagina_pdf}|${f.pn}|${f.descricao}`), f.descricao).toBe(true)
  })
})

describe('configuração do carro', () => {
  const carburadores = (s: string) => itens.filter((i) => i.descricao.startsWith('CARBURADOR de corpo') && situacao(i) === s)

  it('é o 1989 L30 MY6 com C64 e N40, sem freio traseiro a disco nem NV7', () => {
    expect(configuracao).toMatchObject({ ano: 1989, motor: 'L30', cambio: 'MY6', opcionais: ['C64', 'N40'] })
    const base = { secao: '', ano_ini: 1969, ano_fim: 1992, rpo_exclui: [], corte: [] }
    for (const c of ['GH0', 'GH1', 'GH7', 'NV7']) expect(situacao({ ...base, rpo_inclui: [[c]] } as unknown as ItemGm)).toBe('nao')
    for (const i of itens.filter((x) => x.rpo_inclui.some((g) => g.every((c) => /^(GH[017]|NV7)$/.test(c)))))
      expect(situacao(i)).toBe('nao')
  })

  it.skipIf(!catalogo)('o carburador do 89 L30 é o corpo duplo Brosol 52251322', () => {
    expect(carburadores('aplica').map((i) => i.pn)).toEqual(['52251322'])
    expect(carburadores('verificar')).toEqual([])
    const p = pecas.find((x) => x.id === 'carburador')!
    expect(p.pn_gm).toEqual(['52251322'])
    expect(p.nome).toContain('Brosol')
  })

  it('o modelo 69 descarta o que é só de outra carroceria', () => {
    expect(configuracao.modelo).toBe('69')
    for (const modelos of ['NPQR15', 'R15/87']) expect(situacao(linha({ modelos }))).toBe('nao')
    for (const modelos of ['NPQR15/69/87', 'R69', 'NPQR', null]) expect(situacao(linha({ modelos }))).toBe('aplica')
  })

  // número fictício da mesma série: o do carro não entra no repositório público
  const comNumero: Configuracao = { ...configuracao, motor_numero: '9JC200FX' }
  const cortes: [string, string][] = [
    ['AP/M-9JC016', 'aplica'],
    ['AP/M-9JC016AC', 'aplica'],
    ['AS/M-9JC016', 'nao'],
    ['AS/M-9JC015AS', 'nao'],
    ['AP/M-9JI046', 'verificar'],
    ['AS/M-9JI045', 'verificar'],
  ]
  it.each(cortes)('corte de motor %s: %s', (corte, esperado) => {
    // a faixa põe o corte no ano do carro, que é quando a série diferente fica em dúvida
    const i = linha(corte.startsWith('AP') ? { corte: [corte] } : { ano_ini: 1971, ano_fim: 1989, corte: [corte] })
    expect(situacao(i, comNumero)).toBe(esperado)
    expect(situacao(i, configuracao)).toBe(esperado) // basta o "posterior a" público
  })

  it('o corte compara números e ignora o de outro número de cilindros', () => {
    expect(corteDeMotor('AP/M-9JC300', comNumero)).toBe(false)
    expect(corteDeMotor('AS/M-9JC300', comNumero)).toBe(true)
    expect(corteDeMotor('AP/M-9JC300', configuracao)).toBeNull() // sem o número exato não se sabe
    expect(corteDeMotor('4cil:AP/M-9JC300', comNumero)).toBe('outro')
    expect(corteDeMotor('6cil:AP/M-9JC016', comNumero)).toBe(true)
    expect(corteDeMotor('A/P-109543', comNumero)).toBeNull() // chassi
  })

  it.skipIf(!catalogo)('o corte do motor decide bloco, virabrequim e cárter; o platô (série 9JI) segue a verificar', () => {
    const de = (pn: string) => situacao(itens.find((i) => i.pn === pn)!, doCarro)
    expect(['52258328', '94659060', '94659023'].map(de)).toEqual(['aplica', 'aplica', 'aplica'])
    expect(['03876840', '07321810'].map(de)).toEqual(['nao', 'nao'])
    const plato = itens.filter((i) => /^PLAT.* da embreagem/.test(i.descricao) && situacao(i, doCarro) !== 'nao')
    expect(plato.map((i) => [i.pn, situacao(i, doCarro)])).toEqual([['52253501', 'verificar'], ['52256065', 'verificar']])
    const pn = (id: string) => pecas.find((p) => p.id === id)!.pn_gm
    expect([pn('bloco'), pn('virabrequim'), pn('carter'), pn('disco_pressao')]).toEqual([['52258328'], ['94659060'], ['94659023'], undefined])
  })

  it.skipIf(!privada || !catalogo)('o número exato do motor não muda o que o app mostra com o "posterior a"', () => {
    expect(itens.map((i) => situacao(i, doCarro))).toEqual(itens.map((i) => situacao(i)))
  })

  it.skipIf(!python)('a configuração privada é opcional', () => {
    const pasta = mkdtempSync(join(tmpdir(), 'opala-cfg-'))
    try {
      writeFileSync(join(pasta, 'configuracao.json'), JSON.stringify(configuracao))
      expect(regras({ pasta }).config).toEqual(configuracao)
      writeFileSync(join(pasta, 'configuracao_privada.json'), JSON.stringify({ motor_numero: '9JC200FX' }))
      expect(regras({ pasta }).config).toEqual(comNumero)
    } finally {
      rmSync(pasta, { recursive: true, force: true })
    }
  })

  it('o que é privado não está na configuração pública', () => {
    expect(Object.keys(configuracao)).not.toContain('chassi')
    expect(Object.keys(configuracao)).not.toContain('motor_numero')
  })

  it.skipIf(!python || !catalogo)('o filtro em Python e o em TypeScript concordam no catálogo inteiro', () => {
    for (const cfg of [configuracao, doCarro, comNumero]) expect(regras({ cfg, itens }).situacoes).toEqual(itens.map((i) => situacao(i, cfg)))
  })
})

describe('ligação com o 3D e cobertura', () => {
  it.skipIf(!catalogo)('todo pn_gm existe no catálogo e aplica ao carro', () => {
    const aplicam = new Set(itens.filter((i) => situacao(i) === 'aplica').map((i) => i.pn))
    const ligadas = pecas.filter((p) => p.pn_gm)
    expect(ligadas.length).toBeGreaterThan(100)
    for (const p of ligadas) for (const pn of p.pn_gm!) expect(aplicam.has(pn), `${p.id}: ${pn}`).toBe(true)
  })

  it('o lado direito leva o número direito', () => {
    expect(pecas.find((p) => p.id === 'farol_d')!.pn_gm).toEqual(['52250316'])
    expect(pecas.find((p) => p.id === 'farol_e')!.pn_gm).toEqual(['52250315'])
  })

  it.skipIf(!catalogo)('a cobertura separa peças e fixadores, com três casas', () => {
    const c = cobertura(itens, pecas)
    const aplicam = itens.filter((i) => situacao(i) === 'aplica')
    expect(c.pecas.total + c.fixadores.total).toBe(aplicam.length)
    expect(c.fixadores.total).toBe(aplicam.filter(ehFixador).length)
    expect(c.pecas.ligados).toBeGreaterThan(100)
    expect(percentual({ ligados: 1, total: 3 })).toBe('33,333%')
    expect(linhasDaPeca(itens, ['52251322'])[0]).toMatchObject({ substituta: '52251321', qtd: 1, situacao: 'aplica' })
  })

  it('sem o catálogo, o build público diz onde ele está', () => {
    expect(avisoSemCatalogo(true)).toBe('disponível na versão completa')
    expect(avisoSemCatalogo(false)).toContain('importar_catalogo_gm.py')
  })

  it('o PDF, as figuras e a transcrição do catálogo ficam fora do git', () => {
    const ignorados = readFileSync(`${raiz}.gitignore`, 'utf-8')
    expect(ignorados).toContain('refs/')
    expect(ignorados).toContain('public/figs_gm/')
    expect(ignorados).toContain('data/catalogo_gm.json')
    expect(ignorados).toContain('data/fixadores_gm.json')
    expect(ignorados).toContain('data/configuracao_privada.json')
  })
})
