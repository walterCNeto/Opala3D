import { describe, expect, it } from 'vitest'
import chicote from '../data/chicote.json'
import {
  CONTROLES, DESLIGADO, circuitoPorId, circuitos, circuitosDaPeca, componentes, componentesAtivos, comprimento,
  energizado, estadoInicial, fusiveisAtivos, nomeComponente, ordenarCorrente, passosDe, pecaDoFio, pecasDoCircuito,
  pontoEm, type Estado, type Fio,
} from '../src/circuitos'
import { pecas } from '../src/data'
import { useStore } from '../src/store'
import { useCircuitos } from '../src/useCircuitos'

const fios = chicote.fios as Fio[]
const ids = new Set(pecas.map((p) => p.id))
const de = (c: string) => fios.filter((f) => f.circuito === c)
const ativos = (c: string, e: Partial<Estado>) => componentesAtivos(de(c), { ...DESLIGADO, ...e })

describe('peças e chicote', () => {
  it('todo componente físico do circuitos.json tem peça no parts.json', () => {
    expect(Object.keys(componentes).filter((id) => id !== 'terra' && !ids.has(id))).toEqual([])
  })

  it('as peças "_e" dos circuitos têm a "_d"; as sem figura são estimadas', () => {
    for (const id of ['farol_d', 'farolete_d', 'lanterna_tras_d', 'farol_re_d', 'buzina_d', 'interruptor_porta_d'])
      expect(ids.has(id), id).toBe(true)
    const eletricas = pecas.filter((p) => p.sistema === 'eletrica' || p.sistema === 'chicote')
    for (const p of eletricas) expect(!!p.estimado, p.id).toBe(!p.ref_fig)
    const distribuidor = pecas.find((p) => p.id === 'distribuidor')!
    expect(distribuidor.ref_fig).toBe('363')
    expect(distribuidor.itens_ref).toContain('363:15')
    // a tampa (item 1) virou peça própria no lote 15c
    expect(pecas.find((p) => p.id === 'dist_tampa')!.itens_ref).toContain('363:1')
  })

  it('todo trecho tem fio gerado, com cor na legenda; as peças "_e" ganham o ramal direito', () => {
    for (const c of circuitos)
      c.trechos.forEach((cadeia, i) =>
        cadeia.forEach((passo, j) => {
          const doPasso = fios.filter((f) => f.circuito === c.id && f.cadeia === i && f.passo === j)
          const lados = passo.de.endsWith('_e') || passo.para.endsWith('_e') ? 2 : 1
          expect(doPasso.length, `${c.id} ${i}.${j}`).toBe(lados)
          for (const f of doPasso) {
            expect(f.pontos.length, f.id).toBeGreaterThan(1)
            expect(comprimento(f.pontos), f.id).toBeGreaterThan(10)
            expect(f.peca, f.id).toBe(pecaDoFio(passo))
            expect(chicote.legenda).toHaveProperty([f.fio])
          }
        }),
      )
  })

  it('há um chicote selecionável por circuito', () => {
    expect(circuitos).toHaveLength(11)
    for (const c of circuitos) expect(ids.has(`chicote_${c.id}`), c.id).toBe(true)
  })

  it('toda peça acesa por um circuito existe, e o índice reverso acha o circuito', () => {
    for (const c of circuitos) expect(pecasDoCircuito(c).filter((id) => !ids.has(id)), c.id).toEqual([])
    expect(circuitosDaPeca('farol_d').map((c) => c.id)).toEqual(['F'])
    expect(circuitosDaPeca('cabo_terra').map((c) => c.id)).toEqual(['L', 'M'])
    expect(circuitosDaPeca('bloco')).toEqual([])
    expect(nomeComponente('farol_d')).toBe('Farol D (alta e baixa)')
  })
})

describe('caminho da corrente', () => {
  const passo = (de: string, para: string) => ({ de, fio: 'x', para, pontos: [[0, 0, 0], [100, 0, 0]] })

  it('ordena da bateria à massa, qualquer que seja a ordem de entrada', () => {
    const r = ordenarCorrente([passo('lampada', 'terra'), passo('chave', 'lampada'), passo('bateria', 'chave')])
    expect(r.map((f) => f.de)).toEqual(['bateria', 'chave', 'lampada'])
    expect(r.map((f) => f.nivel)).toEqual([0, 1, 2])
    expect(r.map((f) => f.inicio)).toEqual([0, 100, 200])
  })

  it('sem bateria no trecho, começa em quem ninguém alimenta; ciclo não trava', () => {
    expect(ordenarCorrente([passo('painel', 'boia'), passo('chave', 'painel')])[0].de).toBe('chave')
    expect(ordenarCorrente([passo('a', 'b'), passo('b', 'a')]).map((f) => f.nivel)).toEqual([0, 1])
  })

  it('nos circuitos do manual: partida pela bateria, carga pelo alternador', () => {
    for (const c of circuitos) expect(ordenarCorrente(de(c.id)), c.id).toHaveLength(de(c.id).length)
    expect(ordenarCorrente(de('L'))[0].de).toBe('bateria')
    expect(ordenarCorrente(de('M'))[0].de).toBe('alternador')
    const f = ordenarCorrente(de('F'))
    const nivel = (de: string, para: string) => f.find((x) => x.de === de && x.para === para)!.nivel
    expect(nivel('bateria', 'interruptor_luzes')).toBeLessThan(nivel('interruptor_luzes', 'comutador_farol'))
    expect(nivel('caixa_fusiveis', 'farol_e')).toBeLessThan(nivel('farol_e', 'terra'))
  })

  it('pontoEm anda pela polilinha', () => {
    const p = [[0, 0, 0], [10, 0, 0], [10, 10, 0]]
    expect(pontoEm(p, 15)).toEqual([10, 5, 0])
    expect(pontoEm(p, 99)).toEqual([10, 10, 0])
  })
})

describe('interruptores', () => {
  it('desligado, nenhum fio conduz', () => {
    expect(fios.filter((f) => energizado(f, DESLIGADO))).toEqual([])
  })

  it('cada circuito escolhido já aparece funcionando e tem controles', () => {
    for (const c of circuitos) {
      expect(CONTROLES[c.id].length, c.id).toBeGreaterThan(0)
      expect(de(c.id).some((f) => energizado(f, estadoInicial(c.id))), c.id).toBe(true)
    }
  })

  it('faróis: alta e baixa com os seus fusíveis; faroletes sem faróis', () => {
    const baixa = { ...DESLIGADO, luzes: 'farois' as const }
    expect(fusiveisAtivos(de('F'), baixa)).toEqual([6, 9])
    expect(fusiveisAtivos(de('F'), { ...baixa, alta: true })).toEqual([7, 9])
    expect(ativos('F', { luzes: 'farois' }).has('farol_d')).toBe(true)
    expect(ativos('F', { luzes: 'farois', alta: true }).has('painel_instrumentos')).toBe(true)
    expect(ativos('F', { luzes: 'faroletes' }).has('farol_e')).toBe(false)
    expect(ativos('F', { luzes: 'faroletes' }).has('farolete_d')).toBe(true)
  })

  it('setas só do lado escolhido e com a ignição; freio sem ela', () => {
    const e = ativos('H', { ignicao: 'ignicao', seta: 'esquerda' })
    expect([e.has('farolete_e'), e.has('farolete_d'), e.has('lanterna_tras_e'), e.has('lanterna_tras_d')]).toEqual([true, false, true, false])
    expect(ativos('H', { ignicao: 'ignicao', seta: 'direita' }).has('farolete_d')).toBe(true)
    expect(ativos('H', { seta: 'direita' }).size).toBe(0)
    expect(ativos('H', { freio: true }).has('lanterna_tras_d')).toBe(true)
  })

  it('partida aciona o solenoide; faísca só com o motor virando', () => {
    const conduz = (fio: string, e: Partial<Estado>) => de('L').some((f) => f.fio === fio && energizado(f, { ...DESLIGADO, ...e }))
    expect(conduz('TP', { ignicao: 'ignicao' })).toBe(false)
    expect(conduz('TP', { ignicao: 'partida' })).toBe(true)
    expect(conduz('XJ', { ignicao: 'partida' })).toBe(true)
    expect(ativos('L', { ignicao: 'ignicao' }).has('velas')).toBe(false)
    expect(ativos('L', { ignicao: 'partida' }).has('velas')).toBe(true)
    expect(ativos('L', { ignicao: 'ignicao', motor: true }).has('velas')).toBe(true)
  })

  it('buzina, porta, capô e carga', () => {
    expect(ativos('I', { buzina: true }).has('buzina_d')).toBe(true)
    expect(ativos('G', { porta: true }).has('luz_teto')).toBe(true)
    expect(ativos('G', { porta: true }).has('luz_placa')).toBe(false)
    expect(ativos('J', { capo: true }).has('luz_cofre')).toBe(false)
    expect(ativos('J', { capo: true, luzes: 'faroletes' }).has('luz_cofre')).toBe(true)
    expect(ativos('M', { ignicao: 'ignicao' }).has('painel_instrumentos')).toBe(true)
    expect(ativos('M', { ignicao: 'ignicao', motor: true }).has('painel_instrumentos')).toBe(false)
    expect(ativos('M', { ignicao: 'ignicao', motor: true }).has('alternador')).toBe(true)
  })

  it('entrar no modo foca o circuito e sair devolve a vista', () => {
    useStore.setState({ explodir: 0.5 })
    useStore.getState().toggleSistema('rodas')
    useCircuitos.getState().abrir('F')
    expect(useStore.getState().isolado).toEqual(pecasDoCircuito(circuitoPorId.get('F')!))
    expect(useStore.getState()).toMatchObject({ explodir: 0, visiveis: { rodas: true } })
    useCircuitos.getState().fechar()
    expect(useStore.getState()).toMatchObject({ explodir: 0.5, isolado: null, visiveis: { rodas: false } })
    expect(passosDe(circuitoPorId.get('F')!).length).toBeGreaterThan(5)
  })
})
