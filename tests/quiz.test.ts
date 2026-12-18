import { describe, expect, it } from 'vitest'
import { pecas } from '../src/data'
import {
  acertou,
  alvos,
  chaveFiltros,
  distratores,
  filtrarAlvos,
  formatarTempo,
  guardarMelhor,
  lerMelhor,
  melhorQue,
  nomeSemLado,
  opcoesDe,
  placar,
  sortear,
  type Filtros,
} from '../src/quiz'

const todos = alvos(pecas)
const alvo = (chave: string) => todos.find((a) => a.chave === chave)!
const TUDO: Filtros = { sistemas: [...new Set(todos.map((a) => a.sistema))], internas: true, estimadas: true, quantidade: 10 }

/** Gerador determinístico (mulberry32). */
function semente(s: number) {
  return () => {
    s = (s + 0x6d2b79f5) | 0
    let t = Math.imul(s ^ (s >>> 15), 1 | s)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

describe('alvos', () => {
  it('o par _e/_d é um alvo só, com o nome sem o lado', () => {
    expect(alvo('longarina').ids).toEqual(['longarina_e', 'longarina_d'])
    expect(alvo('longarina').nome).toBe('Longarina')
    expect(alvo('roda_diant').nome).toBe('Roda dianteira (liga 6Jx14, 195/70 SR 14)')
    expect(nomeSemLado('Biela 1')).toBe('Biela 1')
    expect(todos.flatMap((a) => a.ids).length).toBe(pecas.length)
    expect(new Set(todos.map((a) => a.nome)).size).toBe(todos.length)
  })

  it('filtra por sistema, internas do motor e estimadas', () => {
    expect(filtrarAlvos(todos, TUDO)).toHaveLength(todos.length)
    const motor = filtrarAlvos(todos, { ...TUDO, sistemas: ['motor'], internas: false, estimadas: false })
    expect(motor.every((a) => a.sistema === 'motor' && !a.interna && !a.estimado)).toBe(true)
    const chaves = motor.map((a) => a.chave)
    expect(chaves).toContain('bloco')
    for (const c of ['pistao_1', 'virabrequim', 'balancins', 'arvore_comando', 'bateria']) expect(chaves).not.toContain(c)
  })
})

describe('sorteio', () => {
  it('não repete peça na rodada e respeita a quantidade', () => {
    for (let s = 0; s < 30; s++) {
      const p = sortear(todos, 20, semente(s))
      expect(p).toHaveLength(20)
      expect(new Set(p.map((x) => x.chave)).size).toBe(20)
      expect(p.filter((x) => x.tipo === 'localizar')).toHaveLength(10)
    }
    expect(new Set(sortear(todos, 'todas', semente(1)).map((x) => x.chave)).size).toBe(todos.length)
    expect(sortear(todos.slice(0, 3), 10, semente(1))).toHaveLength(3)
    expect(sortear([], 10)).toEqual([])
  })

  it('com uma pergunta só, saem os dois tipos ao longo das rodadas', () => {
    const tipos = new Set(Array.from({ length: 30 }, (_, s) => sortear([todos[0]], 10, semente(s))[0].tipo))
    expect(tipos.size).toBe(2)
  })
})

describe('distratores', () => {
  it('são 3, do mesmo sistema, sem duplicatas e sem o par da resposta', () => {
    for (let s = 0; s < 30; s++) {
      const certo = alvo('braco_ctrl_inf')
      const d = distratores(certo, todos, semente(s))
      expect(d).toHaveLength(3)
      expect(d.every((a) => a.sistema === certo.sistema)).toBe(true)
      expect(new Set(d.map((a) => a.nome)).size).toBe(3)
      expect(d.flatMap((a) => a.ids).some((id) => acertou(certo.chave, id))).toBe(false)
    }
  })

  it('completa com outros sistemas quando o dele não basta', () => {
    const certo = alvo('roda_diant') // o sistema de rodas só tem mais um alvo
    const d = distratores(certo, todos, semente(3))
    expect(d).toHaveLength(3)
    expect(d[0].chave).toBe('roda_tras')
    expect(d.slice(1).every((a) => a.sistema !== certo.sistema)).toBe(true)
  })

  it('as 4 opções incluem a certa uma vez', () => {
    const o = opcoesDe(alvo('bloco'), todos, semente(7))
    expect(new Set(o).size).toBe(4)
    expect(o).toContain('bloco')
  })
})

describe('acerto e placar', () => {
  it('vale a peça ou o par _e/_d', () => {
    expect(acertou('longarina', 'longarina_e')).toBe(true)
    expect(acertou('longarina', 'longarina_d')).toBe(true)
    expect(acertou('bloco', 'bloco')).toBe(true)
    expect(acertou('longarina', 'assoalho')).toBe(false)
    expect(acertou('assoalho', 'assoalho_tras')).toBe(false)
    expect(acertou('pistao_1', 'pistao_2')).toBe(false)
  })

  it('conta acertos e percentual', () => {
    expect(placar([true, false, true])).toEqual({ acertos: 2, total: 3, percentual: 67 })
    expect(placar([])).toEqual({ acertos: 0, total: 0, percentual: 0 })
    expect(formatarTempo(65_400)).toBe('1:05')
  })

  it('o melhor placar é o de maior proporção e, no empate, o mais rápido', () => {
    const m = { acertos: 8, total: 10, ms: 60_000 }
    expect(melhorQue(m, null)).toBe(true)
    expect(melhorQue({ ...m, acertos: 9, ms: 90_000 }, m)).toBe(true)
    expect(melhorQue({ ...m, ms: 50_000 }, m)).toBe(true)
    expect(melhorQue({ ...m, ms: 70_000 }, m)).toBe(false)
    expect(melhorQue({ ...m, acertos: 7, ms: 1 }, m)).toBe(false)
  })
})

describe('melhor placar guardado', () => {
  it('a chave depende dos filtros, não da ordem dos sistemas', () => {
    expect(chaveFiltros({ ...TUDO, sistemas: ['b', 'a'] })).toBe(chaveFiltros({ ...TUDO, sistemas: ['a', 'b'] }))
    expect(chaveFiltros({ ...TUDO, quantidade: 20 })).not.toBe(chaveFiltros(TUDO))
    expect(chaveFiltros({ ...TUDO, internas: false })).not.toBe(chaveFiltros(TUDO))
  })

  it('grava e lê; sem storage não lança', () => {
    const mapa = new Map<string, string>()
    const armazem = () => ({ getItem: (k: string) => mapa.get(k) ?? null, setItem: (k: string, v: string) => void mapa.set(k, v) })
    const m = { acertos: 1, total: 2, ms: 3 }
    guardarMelhor('k', m, armazem)
    expect(lerMelhor('k', armazem)).toEqual(m)
    mapa.set('lixo', '{')
    expect(lerMelhor('lixo', armazem)).toBeNull()
    const bloqueado = () => {
      throw new Error('SecurityError')
    }
    expect(() => guardarMelhor('k', m, bloqueado)).not.toThrow()
    expect(lerMelhor('k', bloqueado)).toBeNull()
  })
})
