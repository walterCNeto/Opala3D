import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { avisoSemCatalogo, cobertura, configuracao, corteDeChassi, corteDeMotor, ehFixador, linhasDaPeca, percentual, situacao, type CatalogoGm, type Configuracao, type ItemGm } from '../src/catalogoGm'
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

  it('é o 1989 L30 MY6 com C64, N40, T18 e PD8, sem freio traseiro a disco nem NV7', () => {
    expect(configuracao).toMatchObject({ ano: 1989, motor: 'L30', cambio: 'MY6', opcionais: ['C64', 'N40', 'T18', 'PD8'] })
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

  it('a série R do código de modelo filtra: só as séries com R servem ao chassi ...R69', () => {
    expect(configuracao.serie).toBe('R')
    for (const modelos of ['NPQ69/87', 'PQ', 'NPQ15', 'N69']) expect(situacao(linha({ modelos }))).toBe('nao')
    for (const modelos of ['R69', 'NPQR69', 'NPQR15/69/87', 'PQR69/87', null]) expect(situacao(linha({ modelos }))).toBe('aplica')
    expect(situacao(linha({ modelos: 'R15' }))).toBe('nao') // a série serve, a carroceria 15 não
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

  // chassi fictício: o do carro não entra no repositório; só o sequencial (6 dígitos) é comparado
  const comChassi: Configuracao = { ...configuracao, chassi_sequencial: 200000 }
  const apartir = (corte: string, ano_ini = 1989) => linha({ ano_ini, ano_fim: 1992, corte: [corte] })
  const ate = (corte: string, ano_fim = 1989) => linha({ ano_ini: 1985, ano_fim, corte: [corte] })
  const casosChassi: [string, ItemGm, string][] = [
    ['a partir de, chassi depois do corte', apartir('A/P-150000'), 'aplica'],
    ['a partir de, chassi antes do corte', apartir('A/P-250000'), 'nao'],
    ['a partir de, corte de outro ano-modelo (faixa começa em 1988)', apartir('A/P-250000', 1988), 'aplica'],
    ['até, chassi depois do corte', ate('A/S-150000'), 'nao'],
    ['até, chassi antes do corte', ate('A/S-250000'), 'aplica'],
    ['até, corte do ano seguinte', ate('A/S-150000', 1990), 'aplica'],
    ['corte de 5 dígitos, as duas leituras (n e n*10) cumpridas', apartir('A/P-11677'), 'aplica'],
    ['corte sem número', apartir('A/P-'), 'verificar'],
    ['corte por data', apartir('A/P-30/06/88'), 'verificar'],
    ['corte de outro número de cilindros é ignorado', apartir('4cil:A/P-250000'), 'aplica'],
    ['corte de 6 cilindros vale', apartir('6cil:A/P-250000'), 'nao'],
  ]
  it.each(casosChassi)('corte de chassi: %s', (_, i, esperado) => {
    expect(situacao(i, comChassi)).toBe(esperado)
  })

  // corte de 5 dígitos: o catálogo perdeu um zero, então vale como n e como n*10; só decide quando as duas leituras concordam
  // (sequenciais fictícios: o do carro não entra no repositório)
  const cincoDigitos: [string, string, number, boolean | null][] = [
    ['A/P-11677', 'a partir de: depois de n*10 (116770)', 150000, true],
    ['A/P-11677', 'a partir de: entre n e n*10, a leitura decide', 50000, null],
    ['A/P-11677', 'a partir de: antes de n', 5000, false],
    ['A/S-11677', 'até: antes de n', 5000, true],
    ['A/S-11677', 'até: entre n e n*10, a leitura decide', 50000, null],
    ['A/S-11677', 'até: depois de n*10', 150000, false],
    ['A/P-11677', 'a partir de, no limite de n*10', 116770, true],
    ['A/P-11677', 'a partir de, um abaixo de n*10', 116769, null],
  ]
  it.each(cincoDigitos)('corte de chassi de 5 dígitos %s, %s (sequencial %i)', (corte, _, seq, esperado) => {
    const i = corte.startsWith('A/P') ? apartir(corte) : ate(corte)
    const cfg = { ...configuracao, chassi_sequencial: seq }
    expect(corteDeChassi(corte, i, cfg)).toBe(esperado)
    expect(situacao(i, cfg)).toBe(esperado === null ? 'verificar' : esperado ? 'aplica' : 'nao')
    expect(corteDeChassi(corte, i, { ...cfg, ano: 1988 })).toBeNull() // o corte não é do ano do carro
  })

  it.skipIf(!python)('o corte de 5 dígitos em Python e em TypeScript concordam', () => {
    const itensChassi = cincoDigitos.map(([corte]) => (corte.startsWith('A/P') ? apartir(corte) : ate(corte)))
    for (const seq of [1000, 5000, 50000, 116769, 116770, 150000]) {
      const cfg = { ...configuracao, chassi_sequencial: seq }
      expect(regras({ cfg, itens: itensChassi }).situacoes).toEqual(itensChassi.map((i) => situacao(i, cfg)))
    }
  })

  it('sem o sequencial, vale o resultado gravado no item, que não leva o número do chassi', () => {
    const i = apartir('A/P-250000')
    expect(situacao(i, configuracao)).toBe('verificar')
    expect(situacao({ ...i, corte_chassi: { 'A/P-250000': false } }, configuracao)).toBe('nao')
    expect(situacao({ ...i, corte_chassi: { 'A/P-250000': true } }, configuracao)).toBe('aplica')
    expect(corteDeChassi('A/P-250000', i, comChassi)).toBe(false)
    expect(corteDeChassi('A/S-250000', i, comChassi)).toBeNull() // "até" só decide no fim da faixa
  })

  it.skipIf(!python)('os cortes de chassi em Python e em TypeScript concordam, e o chassi vira sequencial', () => {
    const itensChassi = casosChassi.map(([, i]) => i)
    expect(regras({ cfg: comChassi, itens: itensChassi }).situacoes).toEqual(itensChassi.map((i) => situacao(i, comChassi)))
    const pasta = mkdtempSync(join(tmpdir(), 'opala-cfg-'))
    try {
      writeFileSync(join(pasta, 'configuracao.json'), JSON.stringify(configuracao))
      writeFileSync(join(pasta, 'configuracao_privada.json'), JSON.stringify({ chassi: '9BGAB11AKKC200000' }))
      expect(regras({ pasta }).config.chassi_sequencial).toBe(200000)
      writeFileSync(join(pasta, 'configuracao_privada.json'), JSON.stringify({ chassi: '9BGAB11AJJC200000' })) // outro ano-modelo
      expect(regras({ pasta }).config.chassi_sequencial).toBeUndefined()
    } finally {
      rmSync(pasta, { recursive: true, force: true })
    }
  })

  it.skipIf(!catalogo)('o catálogo classificado leva só o resultado do corte de chassi, nunca o número', () => {
    const com = itens.filter((i) => i.corte_chassi)
    expect(com.length).toBeGreaterThan(0)
    for (const i of com) for (const [corte, v] of Object.entries(i.corte_chassi!)) expect([typeof v, i.corte.includes(corte)]).toEqual(['boolean', true])
    const chassi = (privada as { chassi?: string } | undefined)?.chassi
    if (chassi) expect(readFileSync(`${raiz}data/catalogo_gm.json`, 'utf-8')).not.toContain(chassi)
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

  it.skipIf(!catalogo)('a cobertura separa peças e fixadores, com três casas, e só conta os modeláveis', () => {
    const c = cobertura(itens, pecas)
    const aplicam = itens.filter((i) => situacao(i) === 'aplica')
    const modelaveis = aplicam.filter((i) => i.classe === 'modelavel')
    expect(aplicam.every((i) => i.classe)).toBe(true)
    expect(c.classes.modelavel + c.classes.consumivel_kit + c.classes.duplicado).toBe(aplicam.length)
    expect(c.pecas.total + c.fixadores.total).toBe(modelaveis.length)
    expect(c.pecas.total + c.fixadores.total).toBeLessThan(aplicam.length)
    expect(c.fixadores.total).toBe(modelaveis.filter(ehFixador).length)
    expect(c.pecas.ligados).toBeGreaterThan(100)
    expect(percentual({ ligados: 1, total: 3 })).toBe('33,333%')
    expect(linhasDaPeca(itens, ['52251322'])[0]).toMatchObject({ substituta: '52251321', qtd: 1, situacao: 'aplica' })
  })

  it('a cobertura usa só os itens modeláveis como denominador', () => {
    const item = (pn: string, classe: ItemGm['classe'], descricao = 'PEÇA') => linha({ pn, classe, descricao })
    const lista = [item('A', 'modelavel'), item('B', 'modelavel'), item('C', 'consumivel_kit', 'KIT x'), item('A', 'duplicado'), item('D', 'modelavel', 'PARAFUSO M6')]
    const c = cobertura(lista, [{ pn_gm: ['A'] }])
    expect(c).toMatchObject({ pecas: { ligados: 1, total: 2 }, fixadores: { ligados: 0, total: 1 }, classes: { modelavel: 3, consumivel_kit: 1, duplicado: 1 } })
    expect(cobertura([linha({ pn: 'Z', descricao: 'PEÇA' })], []).pecas.total).toBe(1) // sem classe: conta
  })

  it.skipIf(!python)('classifica kits, jogos de reparo e pares LE/LD', () => {
    const d = (descricao: string, pn: string) => linha({ descricao, pn, pn_entre_parenteses: false })
    const lista = [
      d('KIT alavanca do afogador', '1'), d('JOGO DE REPARO completo da pinça', '2'), d('JOGO de cabos das velas e bobina', '3'),
      d('GRAXA para cubo de roda', '4'), d('LÂMPADA do farol ret. (H4 12V 55/60W)', '5'), d('FLUIDO para freio (1/2 litro) tipo B', '6'),
      d('FAROL conj. LE', '7'), d('FAROL conj. LD', '8'), d('SUPORTE do radiador LE e LD', '9'),
      d('TAMPA', '10'), d('TAMPA repetida em outra figura', '10'), d('PARAFUSO M6', '11'), d('PARAFUSO M6', '11'),
    ]
    const classes = JSON.parse(execFileSync(python!, [`${raiz}tools/classificar_itens.py`, '--stdin'], { input: JSON.stringify({ itens: lista, cfg: configuracao }), encoding: 'utf-8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }))
    expect(classes).toEqual(['consumivel_kit', 'consumivel_kit', 'modelavel', 'consumivel_kit', 'consumivel_kit', 'consumivel_kit', 'modelavel', 'duplicado', 'modelavel', 'modelavel', 'duplicado', 'modelavel', 'duplicado'])
  })

  it.skipIf(!catalogo)('no catálogo real, KIT/JOGO são consumíveis e o lado LD repete o LE', () => {
    const aplicam = itens.filter((i) => situacao(i) === 'aplica')
    for (const i of aplicam.filter((x) => /^(KIT|JOGO DE REPARO)/i.test(x.descricao))) expect(i.classe, i.descricao).toBe('consumivel_kit')
    expect(aplicam.find((i) => i.descricao === 'JOGO de cabos das velas e bobina')?.classe).toBe('modelavel')
    const classe = (descricao: string) => aplicam.find((i) => i.descricao === descricao)?.classe
    expect(classe('SUPORTE dianteiro do motor LE')).toBe('modelavel')
    expect(classe('SUPORTE dianteiro do motor LD')).toBe('duplicado')
    // cada número aparece como modelável uma vez só
    const nums = aplicam.filter((i) => i.pn && i.classe === 'modelavel').map((i) => i.pn)
    expect(new Set(nums).size).toBe(nums.length)
  })

  it.skipIf(!catalogo)('a lanterna traseira da série R69 aplica pelo corte de chassi de 5 dígitos e está ligada ao 3D', () => {
    const r69 = itens.filter((i) => /^LANTERNA traseira L[ED]$/.test(i.descricao) && i.modelos === 'R69')
    expect(r69.map((i) => [i.pn, situacao(i, doCarro)])).toEqual([['52257025', 'aplica'], ['52257026', 'aplica']])
    expect(r69.every((i) => i.corte.some((c) => /^A\/[PS]-\d{5}\.?$/.test(c)))).toBe(true)
    const [e, d] = ['lanterna_tras_e', 'lanterna_tras_d'].map((id) => pecas.find((p) => p.id === id)!.pn_gm)
    expect([e, d]).toEqual([['52257025'], ['52257026']])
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
