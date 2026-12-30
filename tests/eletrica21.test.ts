import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { situacao, type CatalogoGm } from '../src/catalogoGm'
import chicote from '../data/chicote.json'
import cfg from '../data/eletrica21_cfg.json'
import malhas from '../data/acabamento_malhas.json'
import circuitosJson from '../data/circuitos.json'
import {
  DESLIGADO, circuitoPorId, circuitos, componentesAtivos, comAcessorios, energizado, fusiveis, pecasDoCircuito, type Estado, type Fio,
} from '../src/circuitos'
import { pecas } from '../src/data'
import {
  AMPERES_FUSIVEL, BATERIA, CIRCUITOS_DA_CHAVE, CIRCUITOS_DO_FUSIVEL, FONTES_ELETRICA, HZ_LIMPADOR, LIMPADOR, POSICOES_CHAVE,
  cinematicaLimpador, correntePorFusivel, correntesPorCircuito, entradaDoLimpador, fontesLimpador, passoLimpador, pontasDaPalheta,
  tensaoEstimada, valorEletrica,
} from '../src/eletrica21'
import { CONTEXTO_PARADO, fonteValida, valorFonte } from '../src/interior'
import { linhaPorId, linhas } from '../src/linhas'

// Lote 21: elétrica completa (fusíveis, relés, chave, chicote com conectores, limpador, lavador, bateria) e o acumulador do A/C.
// Só lê arquivos que vão para o git; o catálogo GM (privado) só entra se existir.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T | undefined => (existsSync(raiz + caminho) ? (JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T) : undefined)
type Forma = { prims: { p: string; g?: string; m: string; texto?: string }[]; anim?: Record<string, { transf?: { fonte: string }[]; luz?: { fonte: string } }> }
const dados = ler<{ formas: Record<string, Forma>; espelhadas: string[]; limites: Record<string, { min: number[]; max: number[] }> }>('data/eletrica21.json')!
const mecanica = ler<{ formas: Record<string, Forma> }>('data/mecanica20.json')!
const catalogo = ler<CatalogoGm>('data/catalogo_gm.json')
const fios = chicote.fios as Fio[]
const porId = new Map(pecas.map((p) => [p.id, p]))
const novas = [...Object.keys(dados.formas), ...dados.espelhadas.map((i) => i.slice(0, -2) + '_d')]
const de = (c: string) => fios.filter((f) => f.circuito === c)
const ativos = (c: string, e: Partial<Estado>) => componentesAtivos(de(c), { ...DESLIGADO, ...e })
const vivos = (e: Estado) => new Set(fios.filter((f) => energizado(f, e)).map((f) => f.id))

describe('lote 21: peças', () => {
  it('ids únicos; toda forma tem peça no parts.json, procedural (sem glb) e estimada; a "_d" é o espelho da "_e"', () => {
    const ids = pecas.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(Object.keys(dados.formas).length).toBeGreaterThan(60)
    for (const id of novas) {
      const p = porId.get(id)
      expect(p, id).toBeTruthy()
      expect(p!.forma, id).toBeTruthy()
      expect(p!.glb, id).toBeUndefined()
      expect(p!.estimado, id).toBe(true)
    }
    for (const e of dados.espelhadas) expect(porId.get(e.slice(0, -2) + '_d'), e).toBeTruthy()
    // grupos de peças pedidos: caixa e tampa, relés, chave, interruptores, conectores, passa-fios, limpador, lavador, bateria, acumulador
    for (const id of ['tampa_caixa_fusiveis', 'rele_ar_condicionado', 'rele_farol_neblina', 'chave_ignicao_chave', 'atuador_luz_freio', 'atuador_re', 'pino_interruptor_porta_e',
      'manivela_limpador', 'mancal_limpador_e', 'braco_limpador_d', 'palheta_limpador_e', 'reservatorio_lavador', 'bomba_lavador', 'esguicho_lavador_e',
      'bandeja_bateria', 'retentor_bateria', 'acumulador_ac'])
      expect(porId.has(id), id).toBe(true)
    expect(novas.filter((i) => /^conector_[A-N]_[12]$/.test(i))).toHaveLength(24)
    expect(novas.filter((i) => /^passa_fio_/.test(i)).length).toBeGreaterThanOrEqual(8)
    expect(novas.filter((i) => /^marca_fusivel_[1-9]$/.test(i))).toHaveLength(9)
  })

  it('toda fonte de animação existe e dá um número de 0 a 1 em repouso; os materiais dos fios existem na legenda do chicote', () => {
    const todas = { ...dados.formas, acumulador_ac: mecanica.formas.acumulador_ac }
    for (const [id, f] of Object.entries(todas))
      for (const a of Object.values(f.anim ?? {}))
        for (const fonte of [...(a.transf ?? []).map((t) => t.fonte), ...(a.luz ? [a.luz.fonte] : [])]) {
          expect(fonteValida(fonte), `${id}: ${fonte}`).toBe(true)
          const v = valorFonte(fonte, CONTEXTO_PARADO)
          expect(v >= 0 && v <= 1, `${id}: ${fonte}=${v}`).toBe(true)
        }
    const codigos = Object.keys(chicote.legenda).map((c) => 'fio_' + c.replaceAll('/', '_'))
    expect(Object.keys(cfg.cores_fio).sort()).toEqual(codigos.sort())
    for (const f of Object.values(dados.formas)) for (const pr of f.prims) if (pr.m.startsWith('fio_')) expect(codigos).toContain(pr.m)
    for (const s of FONTES_ELETRICA) expect(fonteValida(s), s).toBe(true)
  })

  it('os fios dos conectores seguem as cores do circuitos.json (um fio de cada código do componente, na cor da legenda)', () => {
    for (const c of circuitosJson.circuitos) {
      for (const k of [1, 2]) {
        const f = dados.formas[`conector_${c.id}_${k}`]
        expect(f, `${c.id}_${k}`).toBeTruthy()
        const usados = f.prims.map((p) => p.m).filter((m) => m.startsWith('fio_'))
        for (const m of usados) {
          const codigo = Object.keys(chicote.legenda).find((x) => 'fio_' + x.replaceAll('/', '_') === m)!
          expect(c.trechos.flat().some((p) => p.fio === codigo), `${c.id}: ${codigo}`).toBe(true)
        }
      }
    }
  })

  it('cada peça nova sai no circuito certo do modo Circuitos', () => {
    for (const c of circuitos) {
      const lista = pecasDoCircuito(c)
      expect(lista).toContain(`conector_${c.id}_1`)
      expect(lista).toContain(`conector_${c.id}_2`)
      for (const n of c.fusiveis ?? []) expect(lista).toContain(`marca_fusivel_${n}`)
    }
    expect(pecasDoCircuito(circuitoPorId.get('E')!)).toEqual(expect.arrayContaining(['palheta_limpador_e', 'bomba_lavador']))
  })
})

describe('lote 21: caixa de fusíveis', () => {
  it('as 9 amperagens batem com o circuitos.json e vão em relevo na lâmina de cada fusível', () => {
    expect(AMPERES_FUSIVEL).toHaveLength(9)
    for (const f of fusiveis) {
      const lista = f.amperes.match(/\d+/g)!.map(Number)
      expect(lista, `fusível ${f.pos}`).toContain(AMPERES_FUSIVEL[f.pos - 1])
      const marca = dados.formas[`marca_fusivel_${f.pos}`].prims.find((p) => p.p === 'texto')
      expect(marca?.texto, `fusível ${f.pos}`).toBe(String(AMPERES_FUSIVEL[f.pos - 1]))
    }
  })

  it('o fusível PARE - P. MALAS é de 5 A, como no circuitos.json, mesmo sem número no catálogo (o de 5 A não tem PN próprio)', () => {
    const f = fusiveis.find((x) => /PARE/.test(x.rotulo))!
    expect(f.amperes).toBe('5 A')
    expect(AMPERES_FUSIVEL[f.pos - 1]).toBe(5)
    expect(dados.formas[`marca_fusivel_${f.pos}`].prims.find((p) => p.p === 'texto')?.texto).toBe('5')
    expect(porId.get(`marca_fusivel_${f.pos}`)?.pn_gm ?? []).toEqual([])
  })

  it('cada fusível protege os circuitos certos (a tabela do manual: 1 buzina; 2 freio e mala; 3 teto e limpador; 4 setas e ré; 5 acendedor; 6 baixa; 7 alta; 8 traseira e cofre; 9 painel)', () => {
    expect(CIRCUITOS_DO_FUSIVEL).toEqual({ 1: ['I'], 2: ['H', 'J'], 3: ['E', 'G'], 4: ['H'], 5: ['J'], 6: ['F'], 7: ['F'], 8: ['G', 'J'], 9: ['E', 'F'] })
    // o campo "fusiveis" de cada circuito é um subconjunto dessa tabela
    for (const c of circuitos) for (const n of c.fusiveis ?? []) expect(CIRCUITOS_DO_FUSIVEL[n], `${c.id}: fusível ${n}`).toContain(c.id)
  })

  it('um fusível queimado apaga só os circuitos dele; os outros seguem acesos', () => {
    const tudo = (alta: boolean): Estado => ({
      ...DESLIGADO, ignicao: 'ignicao', luzes: 'farois', alta, seta: 'esquerda', freio: true, re: true, buzina: true, limpador: true, acendedor: true,
      porta: true, capo: true, portaMalas: true,
    })
    for (const n of [1, 2, 3, 4, 5, 6, 7, 8, 9]) {
      const antes = tudo(n === 7)
      const depois = { ...antes, queimados: [n] }
      const apagou = [...vivos(antes)].filter((id) => !vivos(depois).has(id))
      expect(apagou.length, `fusível ${n}`).toBeGreaterThan(0)
      const circuitosApagados = [...new Set(apagou.map((id) => fios.find((f) => f.id === id)!.circuito))].sort()
      // a posição 2 (freio e mala) e a 8 (traseira e cofre) dividem dois circuitos; cada um só perde o ramo dele
      expect(circuitosApagados, `fusível ${n}`).toEqual(CIRCUITOS_DO_FUSIVEL[n])
      // nenhum fio aceso de outro circuito mudou, e nada se acendeu
      expect([...vivos(depois)].filter((id) => !vivos(antes).has(id))).toEqual([])
    }
    // a buzina: sem o fusível 1 o relé não fecha
    expect(ativos('I', { buzina: true, queimados: [1] }).has('buzina_e')).toBe(false)
    expect(ativos('I', { buzina: true }).has('buzina_e')).toBe(true)
    // os faróis de luz baixa e de luz alta têm fusíveis separados
    const entrada = (cadeia: number) => fios.find((f) => f.circuito === 'F' && f.cadeia === cadeia && f.de === 'caixa_fusiveis' && f.para === 'farol_e')!
    const baixa = { ...DESLIGADO, luzes: 'farois' as const }
    expect(energizado(entrada(1), baixa)).toBe(true)
    expect(energizado(entrada(1), { ...baixa, queimados: [6] })).toBe(false)
    expect(energizado(entrada(0), { ...baixa, alta: true, queimados: [6] })).toBe(true)
    expect(energizado(entrada(0), { ...baixa, alta: true, queimados: [7] })).toBe(false)
  })

  it('o fusível queimado se vê no 3D: o filete some e aparece a marca escura (fonte queimado:N)', () => {
    for (let n = 1; n <= 9; n++) {
      const f = dados.formas[`marca_fusivel_${n}`]
      expect(f.anim?.filete?.transf?.[0].fonte).toBe(`queimado:${n}`)
      expect(f.anim?.queima?.transf?.[0].fonte).toBe(`queimado:${n}`)
      const ctx = { chave: 'ignicao' as const, freio: false, re: false, porta: false, caixaFusiveis: 0, limpFase: 0, lavFase: 0, compressorAcoplado: false }
      expect(valorEletrica(`queimado:${n}`, { ...ctx, queimados: [] })).toBe(0)
      expect(valorEletrica(`queimado:${n}`, { ...ctx, queimados: [n] })).toBe(1)
      expect(valorEletrica(`queimado:${n}`, { ...ctx, queimados: [n === 1 ? 2 : 1] })).toBe(0)
    }
    expect(valorFonte('caixa_aberta', { ...CONTEXTO_PARADO, caixaFusiveis: 1 })).toBe(1)
    expect(valorFonte('queimado:3', { ...CONTEXTO_PARADO, queimados: [3] })).toBe(1)
  })
})

describe('lote 21: chave de ignição, circuitos e partida', () => {
  const todos = (ignicao: Estado['ignicao'], motor = false): Estado => ({
    ...DESLIGADO, ignicao, motor, limpador: true, acendedor: true, seta: 'esquerda',
  })
  const partida = (e: Estado) => energizado(fios.find((f) => f.circuito === 'L' && f.fio === 'TP')!, e)
  const circuitosVivos = (e: Estado) => [...new Set(fios.filter((f) => energizado(f, e)).map((f) => f.circuito))].sort()
  const fio = (c: string, cadeia: number, predicado: (f: Fio) => boolean = () => true) => fios.find((f) => f.circuito === c && f.cadeia === cadeia && predicado(f))!

  it('quatro posições, em ordem, e a chave gira 0 a 90 graus no cilindro', () => {
    expect(POSICOES_CHAVE).toEqual(['desligada', 'acessorios', 'ignicao', 'partida'])
    const graus = POSICOES_CHAVE.map((p) => valorEletrica('chave_posicao', { chave: p, freio: false, re: false, porta: false, caixaFusiveis: 0, queimados: [], limpFase: 0, lavFase: 0, compressorAcoplado: false }) * 90)
    expect(graus).toEqual([0, 30, 60, 90])
  })

  it('desligada: o limpador, o acendedor, o painel e as setas não têm corrente', () => {
    const e = todos('desligada')
    expect(energizado(fio('E', 0), e)).toBe(false)
    expect(energizado(fio('J', 0), e)).toBe(false)
    expect(circuitosVivos(e)).not.toContain('C')
    expect(energizado(fio('H', 1, (f) => f.de === 'pisca'), e)).toBe(false)
  })

  it('acessórios: limpador e acendedor passam a ter corrente; o painel e as setas continuam apagados', () => {
    const e = todos('acessorios')
    expect(comAcessorios(e)).toBe(true)
    expect(energizado(fio('E', 0), e)).toBe(true)
    expect(energizado(fio('J', 0), e)).toBe(true)
    expect(circuitosVivos(e)).not.toContain('C')
    expect(circuitosVivos(e)).not.toContain('D')
    expect(energizado(fio('H', 1, (f) => f.de === 'pisca'), e)).toBe(false)
    expect(energizado(fio('M', 0), e)).toBe(false)
  })

  it('ignição: acendem as luzes-espia (A óleo, M carga), o painel (C, D) e as setas; sem motor de partida', () => {
    const e = todos('ignicao')
    for (const c of ['A', 'C', 'D', 'M']) expect(circuitosVivos(e), c).toContain(c)
    expect(energizado(fio('H', 1, (f) => f.de === 'pisca'), e)).toBe(true)
    expect(partida(e)).toBe(false)
    expect(partida(todos('desligada'))).toBe(false)
  })

  it('partida: o circuito L (motor de partida) tem corrente só aqui, e a luz de óleo continua acesa', () => {
    const e = todos('partida')
    expect(partida(e)).toBe(true)
    expect(circuitosVivos(e)).toContain('A')
    expect(ativos('L', { ignicao: 'partida' }).has('motor_partida')).toBe(true)
  })

  it('motor funcionando: o alternador carrega; a luz de óleo e a de carga apagam', () => {
    const girando = { ...todos('ignicao'), motor: true }
    expect(circuitosVivos(girando)).not.toContain('A')
    expect(energizado(fio('M', 1, (f) => f.fio === 'XG'), girando)).toBe(false) // luz BAT apaga
    expect(energizado(fio('M', 0, (f) => f.fio !== 'XG' && f.fio !== 'UO/ZG' && f.fio !== 'VC/VD'), girando)).toBe(true)
  })

  it('a tabela de circuitos por posição bate com o que as regras energizam', () => {
    for (const p of POSICOES_CHAVE) {
      const base = circuitosVivos({ ...DESLIGADO, ignicao: p, limpador: true, acendedor: true, motor: false, seta: 'esquerda' })
      for (const c of CIRCUITOS_DA_CHAVE[p]) expect(base, `${p}: ${c}`).toContain(c)
    }
    expect(CIRCUITOS_DA_CHAVE.desligada).toEqual([])
  })

  it('o limpador e o acendedor, ligados, só têm corrente da posição acessórios em diante', () => {
    for (const p of POSICOES_CHAVE) expect(comAcessorios({ ...DESLIGADO, ignicao: p })).toBe(p !== 'desligada')
  })
})

describe('lote 21: limpador do para-brisa', () => {
  const contorno = (malhas.contornos as Record<string, number[][]>).vidro_parabrisa.map(([, y, z]) => [z, y])
  const dentro = (z: number, y: number) => {
    let d = false
    for (let i = 0, j = contorno.length - 1; i < contorno.length; j = i++) {
      const [zi, yi] = contorno[i]
      const [zj, yj] = contorno[j]
      if (yi > y !== yj > y && z < ((zj - zi) * (y - yi)) / (yj - yi) + zi) d = !d
    }
    return d
  }
  const fases = Array.from({ length: 201 }, (_, i) => i / 200)

  it('o braço varre de ' + LIMPADOR.psi_park + ' a ' + LIMPADOR.psi_max + ' graus: estacionado na fase 0, no alto na metade, e volta', () => {
    const psi = fases.map((f) => cinematicaLimpador(f).psi)
    expect(psi[0]).toBeCloseTo(LIMPADOR.psi_park, 3)
    expect(Math.min(...psi)).toBeCloseTo(LIMPADOR.psi_park, 2)
    expect(Math.max(...psi)).toBeCloseTo(LIMPADOR.psi_max, 2)
    expect(Math.max(...psi) - Math.min(...psi)).toBeGreaterThan(90)
    // sobe até a metade do ciclo e desce depois, sem voltar atrás no meio (uma só ida e volta)
    const alto = psi.indexOf(Math.max(...psi))
    expect(alto).toBeGreaterThan(70)
    expect(alto).toBeLessThan(130)
    for (let i = 1; i <= alto; i++) expect(psi[i]).toBeGreaterThanOrEqual(psi[i - 1] - 1e-9)
    for (let i = alto + 1; i < psi.length; i++) expect(psi[i]).toBeLessThanOrEqual(psi[i - 1] + 1e-9)
  })

  it('as pontas das duas palhetas ficam dentro do contorno do vidro, nos dois extremos do curso e no caminho todo', () => {
    expect(contorno.length).toBeGreaterThan(20)
    for (const lado of ['e', 'd'] as const)
      for (const f of fases) {
        const psi = cinematicaLimpador(f).psi
        for (const [, y, z] of pontasDaPalheta(lado, psi)) expect(dentro(z, y), `${lado} fase ${f} psi ${psi.toFixed(1)}: z=${z.toFixed(0)} y=${y.toFixed(0)}`).toBe(true)
      }
    // as palhetas não se cruzam: a do motorista fica sempre do lado negativo de z em relação à ponta da outra
    for (const f of fases) {
      const psi = cinematicaLimpador(f).psi
      const [, pe] = pontasDaPalheta('e', psi)
      const [, pd] = pontasDaPalheta('d', psi)
      expect(pe[2]).toBeLessThan(pd[2] + 1e-6) // ponta E à esquerda da ponta D (as duas giram juntas, no mesmo sentido)
    }
  })

  it('a constante do gerador (tools/lote21.py, no cfg) e a conta do app dão as mesmas faixas', () => {
    const psi = fases.map((f) => cinematicaLimpador(f).psi)
    expect(Math.min(...psi)).toBeCloseTo(LIMPADOR.faixas.psi[0], 1)
    expect(Math.max(...psi)).toBeCloseTo(LIMPADOR.faixas.psi[1], 1)
    // as fontes normalizadas valem 0 na fase 0 (a geometria está modelada estacionada) e ficam entre 0 e 1
    const f0 = fontesLimpador(0)
    expect(f0.psi).toBeCloseTo(0, 3)
    for (const v of Object.values(f0)) expect(v >= -1e-9 && v <= 1 + 1e-9).toBe(true)
    for (const f of fases) for (const v of Object.values(fontesLimpador(f))) expect(v >= -1e-9 && v <= 1 + 1e-9).toBe(true)
    expect(fontesLimpador(0.5).psi).toBeGreaterThan(0.95)
  })

  it('o motor leva o braço à posição de repouso ao desligar; sem corrente (fusível 3 queimado ou chave desligada) ele para onde está', () => {
    const lig: Estado = { ...DESLIGADO, ignicao: 'acessorios', limpador: true }
    let fase = 0
    for (let i = 0; i < 60; i++) fase = passoLimpador(fase, 1 / 60, entradaDoLimpador(lig))
    expect(fase).toBeGreaterThan(0.3) // 1 s a 0,7 volta/s
    // vel 2 é mais rápido que a 1
    const um = passoLimpador(0, 0.5, entradaDoLimpador({ ...lig, limpadorVel: 1 }))
    const dois = passoLimpador(0, 0.5, entradaDoLimpador({ ...lig, limpadorVel: 2 }))
    expect(dois).toBeGreaterThan(um)
    expect(HZ_LIMPADOR[2]).toBeGreaterThan(HZ_LIMPADOR[1])
    // desligou o interruptor no meio do curso: estaciona
    const desl: Estado = { ...lig, limpador: false }
    let f = 0.4
    for (let i = 0; i < 600 && f > 0; i++) f = passoLimpador(f, 1 / 60, entradaDoLimpador(desl))
    expect(f).toBe(0)
    // fusível 3 queimado: para onde estava
    const queimado: Estado = { ...lig, queimados: [3] }
    expect(passoLimpador(0.4, 1, entradaDoLimpador(queimado))).toBe(0.4)
    expect(passoLimpador(0.4, 1, entradaDoLimpador({ ...lig, ignicao: 'desligada' }))).toBe(0.4)
  })
})

describe('lote 21: corrente e tensão estimadas', () => {
  it('a corrente por circuito soma as cargas ligadas e cada carga tem o fusível dela; fusível queimado: sem corrente', () => {
    const e: Estado = { ...DESLIGADO, ignicao: 'ignicao', luzes: 'farois', freio: true, limpador: true, limpadorVel: 2 }
    const c = correntesPorCircuito(e)
    const f = c.find((x) => x.circuito === 'F')!
    expect(f.amperes).toBeGreaterThan(8)
    expect(f.fusiveis).toEqual([6, 9])
    const por = correntePorFusivel(e)
    expect(por[6]).toBeCloseTo(8.8, 6)
    expect(por[3]).toBeCloseTo(6, 6) // limpador na velocidade 2
    expect(por[2]).toBeGreaterThan(3)
    const sem = correntesPorCircuito({ ...e, queimados: [6] }).find((x) => x.circuito === 'F')!
    expect(sem.fusiveis).not.toContain(6)
    expect(correntePorFusivel({ ...e, queimados: [6] })[6]).toBeUndefined()
    // a amperagem do fusível aguenta a carga normal
    for (const [n, a] of Object.entries(por)) expect(a, `fusível ${n}`).toBeLessThan(AMPERES_FUSIVEL[+n - 1])
  })

  it('a tensão estimada tem três decimais: a bateria cai com a carga; com o motor girando o alternador segura 14 V', () => {
    const parado = tensaoEstimada({ ...DESLIGADO }, 0)
    expect(parado.tensao).toBeCloseTo(BATERIA.v0, 3)
    expect(parado.fonte).toBe('bateria')
    const carga = tensaoEstimada({ ...DESLIGADO, ignicao: 'ignicao', luzes: 'farois', alta: true }, 0)
    expect(carga.tensao).toBeLessThan(parado.tensao)
    const partida = tensaoEstimada({ ...DESLIGADO, ignicao: 'partida' }, 0)
    expect(partida.tensao).toBeLessThan(11)
    const girando = tensaoEstimada({ ...DESLIGADO, ignicao: 'ignicao', motor: true }, 800)
    expect(girando.fonte).toBe('alternador')
    expect(girando.tensao).toBeGreaterThan(13.5)
    for (const v of [parado, carga, partida, girando]) expect(Number(v.tensao.toFixed(3))).toBe(v.tensao)
    expect(tensaoEstimada({ ...DESLIGADO, ignicao: 'ignicao', motor: true }, 0).fonte).toBe('bateria') // sem rotação o alternador não carrega
  })
})

describe('lote 21: acumulador do A/C (correção do lote 20)', () => {
  const dist = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])

  it('não há filtro secador: o carro tem acumulador na sucção e tubo de orifício no líquido', () => {
    expect(porId.has('filtro_secador')).toBe(false)
    expect(dados.formas.filtro_secador).toBeUndefined()
    expect(mecanica.formas.filtro_secador).toBeUndefined()
    expect(linhas.some((l) => /filtro_secador/.test(JSON.stringify(l)))).toBe(false)
    expect(porId.get('acumulador_ac')?.sistema).toBe('ar_condicionado')
    expect(porId.get('tubo_expansao')?.pn_gm).toEqual(['03033879'])
  })

  it('a sucção vai do evaporador ao acumulador e dele ao compressor; o líquido vai do condensador ao evaporador pelo tubo de orifício', () => {
    const ac = linhaPorId.get('ac_succao_evaporador')!
    const comp = linhaPorId.get('ac_succao')!
    expect([ac.origem.peca, ac.destino.peca]).toEqual(['evaporador', 'acumulador_ac'])
    expect([comp.origem.peca, comp.destino.peca]).toEqual(['acumulador_ac', 'compressor_ar'])
    const liq = linhaPorId.get('ac_liquido_evaporador')!
    expect([liq.origem.peca, liq.destino.peca]).toEqual(['condensador', 'tubo_expansao']) // o tubo de orifício entra direto na boca do evaporador
    expect(liq.isenta).toBeUndefined() // a folga é medida por malha: não há mais isenção por caixa
    expect(linhaPorId.has('ac_liquido_secador')).toBe(false)
    // nenhuma linha de líquido toca o acumulador e nenhuma de sucção toca o condensador
    for (const l of linhas.filter((x) => x.sistema === 'ar_condicionado')) {
      const liquido = /liquido/.test(l.id)
      if (liquido) expect([l.origem.peca, l.destino.peca]).not.toContain('acumulador_ac')
      if (/succao/.test(l.id)) expect([l.origem.peca, l.destino.peca]).not.toContain('condensador')
    }
    // as pontas das linhas chegam às bocas do acumulador (±40 mm do centro da peça)
    const pos = porId.get('acumulador_ac')!.geo.pos
    expect(dist(ac.pontos[ac.pontos.length - 1], pos)).toBeLessThan(120)
    expect(dist(comp.pontos[0], pos)).toBeLessThan(120)
    // o acumulador fica na frente do evaporador e junto do compressor, entre ele e a bateria (foto do cofre; tests/carro_real.test.ts mede a posição)
    const evap = porId.get('evaporador')!.geo.pos
    const compressor = porId.get('compressor_ar')!.geo.pos
    expect(pos[0]).toBeGreaterThan(evap[0])
    expect(dist(pos, compressor)).toBeLessThan(dist(pos, evap))
  })

  it('o painel do A/C fala do acumulador na sucção, e não de um filtro na linha de líquido', () => {
    const fonte = readFileSync(raiz + 'src/PainelLinhas.tsx', 'utf-8')
    expect(fonte).not.toMatch(/filtro.secador/i)
    expect(fonte).toMatch(/acumulador/i)
  })
})

describe('lote 21: catálogo e arquivos públicos', () => {
  it.skipIf(!catalogo)('todo pn_gm das peças novas existe no catálogo e aplica ao Opala 1989', () => {
    const aplicam = new Set(catalogo!.itens.filter((i) => situacao(i) === 'aplica').map((i) => i.pn))
    const lote = [...novas, 'acumulador_ac'].map((i) => porId.get(i)!)
    let comPn = 0
    for (const p of lote)
      for (const n of [...(p.pn_gm ?? []), ...(p.pn_gm_d ?? [])]) {
        expect(aplicam.has(n), `${p.id}: ${n}`).toBe(true)
        comPn++
      }
    expect(comPn).toBeGreaterThan(15)
    expect(porId.get('acumulador_ac')!.pn_gm).toEqual(['01132040'])
  })

  it('nada do catálogo GM, das figuras ou do manual vai nos dados do lote 21 (formas procedurais, sem logotipo, sem texto de catálogo)', () => {
    expect(JSON.stringify(dados)).not.toMatch(/catalogo_gm|figs_gm|material da GM; uso local|fixadores_gm|General Motors|Chevrolet/i)
    expect(JSON.stringify(cfg)).not.toMatch(/catalogo_gm|figs_gm|material da GM; uso local/i)
    const fonte = readFileSync(raiz + 'src/eletrica21.ts', 'utf-8')
    expect(fonte).not.toMatch(/catalogo_gm|fixadores_gm|figs_gm/)
  })

  it('as peças novas não trazem o catálogo privado: só números e itens (pn_gm e itens_gm); sem logotipo no texto', () => {
    for (const id of novas) {
      const p = porId.get(id)!
      expect(JSON.stringify(p)).not.toMatch(/logotipo|logo da|Chevrolet|General Motors/i)
    }
  })
})

describe('geradores sem filtro secador', () => {
  it('nenhum dado gerado (parts, linhas, formas) cita filtro_secador, nem as fontes dos lotes 16c e 20', () => {
    for (const arq of ['data/parts.json', 'data/linhas.json', 'data/eletrica21.json', 'data/eletrica21_cfg.json', 'data/mecanica20.json', 'tools/lote16c.py', 'tools/lote20.py']) {
      const texto = existsSync(raiz + arq) ? readFileSync(raiz + arq, 'utf-8') : ''
      expect(texto, arq).not.toMatch(/filtro_secador|ac_liquido_secador/)
    }
  })
})
