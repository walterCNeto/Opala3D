import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { pecas } from '../src/data'
import { useStore } from '../src/store'
import { useQuiz } from '../src/useQuiz'
import { useMontagem } from '../src/useMontagem'
import { useCircuitos } from '../src/useCircuitos'
import { useFixadores } from '../src/useFixadores'
import { buscarPecas } from '../src/menu/busca'
import {
  ALTURA_MIN, BARRA, BARRA_H, LARGURA_MIN, LARGURA_PADRAO, MODOS, alturaGaveta, disposicao, encaixeDaGaveta, estreito, limitarPosicao, limitarTamanho,
  painelDaFrente, useLayout,
} from '../src/menu/layout'
import { abrirModo, alternarModo, fecharModo, iniciarSincronia, tratarTecla } from '../src/menu/modos'

/** localStorage de mentira: o ambiente de teste é o node, sem navegador. */
function falsoLocalStorage() {
  const dados = new Map<string, string>()
  return {
    dados,
    getItem: vi.fn((k: string) => dados.get(k) ?? null),
    setItem: vi.fn((k: string, v: string) => void dados.set(k, v)),
    removeItem: vi.fn((k: string) => void dados.delete(k)),
  }
}

const GRANDE = { w: 1280, h: 720 }
const CELULAR = { w: 390, h: 844 }
let ls: ReturnType<typeof falsoLocalStorage>
let desligar: () => void

const limpar = () => {
  useLayout.setState({ ...useLayout.getInitialState(), viewport: GRANDE })
  useStore.getState().selecionar(null)
  if (useStore.getState().isolado) useStore.getState().mostrarTudo()
  useQuiz.getState().fechar()
  useMontagem.getState().fechar()
  useCircuitos.getState().fechar()
  useFixadores.getState().selecionar(null)
}

beforeEach(() => {
  ls = falsoLocalStorage()
  vi.stubGlobal('localStorage', ls)
  limpar()
  desligar = iniciarSincronia()
})
afterEach(() => {
  desligar()
  limpar()
  vi.unstubAllGlobals()
})

const aberto = (id: (typeof MODOS)[number]['id']) => useLayout.getState().paineis[id].aberto

describe('abrir e fechar painéis', () => {
  it('são nove modos, na ordem da barra, com as teclas 1 a 9', () => {
    expect(MODOS.map((m) => m.id)).toEqual(['peca', 'funcionamento', 'circuitos', 'interior', 'linhas', 'catalogo', 'quiz', 'montagem', 'ajustes'])
    expect(MODOS.map((m) => m.tecla)).toEqual(['1', '2', '3', '4', '5', '6', '7', '8', '9'])
  })

  it('vários painéis ficam abertos e clicar traz o painel para a frente', () => {
    const L = () => useLayout.getState()
    L().abrir('interior')
    L().abrir('linhas')
    expect(aberto('interior') && aberto('linhas')).toBe(true)
    expect(painelDaFrente(L().paineis)).toBe('linhas')
    L().trazer('interior')
    expect(painelDaFrente(L().paineis)).toBe('interior')
    L().fechar('interior')
    expect(aberto('interior')).toBe(false)
    expect(painelDaFrente(L().paineis)).toBe('linhas')
  })

  it('alternar: fechado abre, atrás vem para a frente, na frente fecha', () => {
    alternarModo('interior')
    alternarModo('linhas')
    expect(aberto('interior') && aberto('linhas')).toBe(true)
    alternarModo('interior')
    expect(painelDaFrente(useLayout.getState().paineis)).toBe('interior')
    alternarModo('interior')
    expect(aberto('interior')).toBe(false)
  })

  it('o painel acompanha o estado que já existia: circuitos, quiz, montagem', () => {
    abrirModo('circuitos')
    expect(useCircuitos.getState().aberto).toBe(true)
    expect(aberto('circuitos')).toBe(true)
    fecharModo('circuitos')
    expect(useCircuitos.getState().aberto).toBe(false)
    expect(aberto('circuitos')).toBe(false)

    abrirModo('quiz')
    expect(useQuiz.getState().fase).not.toBe('fechado')
    expect(aberto('quiz')).toBe(true)
    // o quiz tem a cena só para ele: circuitos não abre por cima
    abrirModo('circuitos')
    expect(useCircuitos.getState().aberto).toBe(false)
    expect(aberto('circuitos')).toBe(false)
    abrirModo('montagem')
    expect(useQuiz.getState().fase).toBe('fechado')
    expect(aberto('quiz')).toBe(false)
    expect(aberto('montagem')).toBe(true)
    fecharModo('montagem')
    expect(useMontagem.getState().fase).toBe('fechado')
    expect(aberto('montagem')).toBe(false)
  })

  it('escolher uma peça abre o painel da peça; fechar o painel limpa a seleção', () => {
    useStore.getState().selecionar(pecas[0].id)
    expect(aberto('peca')).toBe(true)
    fecharModo('peca')
    expect(useStore.getState().selecionada).toBeNull()
    expect(aberto('peca')).toBe(false)
    // sem seleção, o painel fecha sozinho
    useStore.getState().selecionar(pecas[1].id)
    useStore.getState().selecionar(null)
    expect(aberto('peca')).toBe(false)
  })

  it('no quiz a peça selecionada não abre o painel da peça (não entrega a resposta)', () => {
    abrirModo('quiz')
    useStore.getState().selecionar(pecas[0].id)
    expect(aberto('peca')).toBe(false)
  })
})

describe('atalhos', () => {
  it('as teclas 1 a 9 abrem os modos na ordem da barra', () => {
    expect(tratarTecla({ key: '4' })).toBe(true)
    expect(aberto('interior')).toBe(true)
    tratarTecla({ key: '5' })
    expect(aberto('linhas')).toBe(true)
    tratarTecla({ key: '9' })
    expect(aberto('ajustes')).toBe(true)
    tratarTecla({ key: '6' })
    expect(aberto('catalogo')).toBe(true)
  })

  it('Esc fecha o painel da frente, um por vez; sem painel, deixa passar', () => {
    tratarTecla({ key: '4' })
    tratarTecla({ key: '5' })
    expect(tratarTecla({ key: 'Escape' })).toBe(true)
    expect(aberto('linhas')).toBe(false)
    expect(aberto('interior')).toBe(true)
    tratarTecla({ key: 'Escape' })
    expect(aberto('interior')).toBe(false)
    expect(tratarTecla({ key: 'Escape' })).toBe(false)
  })

  it('"/" abre a busca e o Esc fecha a busca antes do painel', () => {
    tratarTecla({ key: '4' })
    expect(tratarTecla({ key: '/' })).toBe(true)
    expect(useLayout.getState().buscaAberta).toBe(true)
    tratarTecla({ key: 'Escape' })
    expect(useLayout.getState().buscaAberta).toBe(false)
    expect(aberto('interior')).toBe(true)
  })

  it('digitando num campo, ou com Ctrl/Alt, ou com um diálogo aberto, as teclas passam', () => {
    expect(tratarTecla({ key: '4', alvoEditavel: true })).toBe(false)
    expect(tratarTecla({ key: '/', alvoEditavel: true })).toBe(false)
    expect(tratarTecla({ key: '4', ctrlKey: true })).toBe(false)
    expect(tratarTecla({ key: '4', altKey: true })).toBe(false)
    expect(tratarTecla({ key: '4', dialogoAberto: true })).toBe(false)
    expect(aberto('interior')).toBe(false)
  })
})

describe('persistência no localStorage', () => {
  it('grava posição, tamanho e estado a cada mudança', () => {
    const L = () => useLayout.getState()
    L().abrir('interior')
    L().mover('interior', 300, 120)
    L().redimensionar('interior', 520, 400)
    L().recolher('interior')
    L().fixar('linhas')
    const salvo = JSON.parse(ls.dados.get('opala3d.menu.v1')!)
    expect(salvo.paineis.interior).toMatchObject({ aberto: true, x: 300, y: 120, w: 520, h: 400, recolhido: true })
    expect(salvo.paineis.linhas.fixado).toBe(true)
  })

  it('restaura o que foi salvo', () => {
    const L = () => useLayout.getState()
    L().abrir('interior')
    L().mover('interior', 310, 90)
    L().redimensionar('interior', 500, 380)
    L().fixar('linhas')
    L().recolher('linhas')
    useLayout.setState({ ...useLayout.getInitialState(), viewport: GRANDE })
    expect(aberto('interior')).toBe(false)
    L().restaurar()
    expect(L().paineis.interior).toMatchObject({ aberto: true, x: 310, y: 90, w: 500, h: 380 })
    expect(L().paineis.linhas).toMatchObject({ fixado: true, recolhido: true })
  })

  it('só os modos de ajuste reabrem sozinhos; os ligados à cena não', () => {
    const L = () => useLayout.getState()
    L().abrir('circuitos')
    L().abrir('catalogo')
    useLayout.setState({ ...useLayout.getInitialState(), viewport: GRANDE })
    L().restaurar()
    expect(aberto('catalogo')).toBe(true)
    expect(aberto('circuitos')).toBe(false)
  })

  it('primeira visita em tela larga abre o Ajustes; no celular, nada', () => {
    useLayout.getState().restaurar()
    expect(aberto('ajustes')).toBe(true)
    useLayout.setState({ ...useLayout.getInitialState(), viewport: CELULAR })
    useLayout.getState().restaurar()
    expect(aberto('ajustes')).toBe(false)
  })

  it('dado salvo estragado ou localStorage que falha não derruba o menu', () => {
    ls.dados.set('opala3d.menu.v1', '{isto não é json')
    expect(() => useLayout.getState().restaurar()).not.toThrow()
    ls.dados.set('opala3d.menu.v1', JSON.stringify({ paineis: { interior: { x: 'a', w: null, h: {} } } }))
    expect(() => useLayout.getState().restaurar()).not.toThrow()
    ls.setItem.mockImplementation(() => {
      throw new Error('cota')
    })
    ls.getItem.mockImplementation(() => {
      throw new Error('bloqueado')
    })
    expect(() => useLayout.getState().abrir('linhas')).not.toThrow()
    expect(aberto('linhas')).toBe(true)
    expect(() => useLayout.getState().restaurar()).not.toThrow()
  })

  it('sem localStorage nenhum (navegador bloqueado), segue sem lembrar', () => {
    vi.stubGlobal('localStorage', undefined)
    expect(() => useLayout.getState().abrir('linhas')).not.toThrow()
    expect(() => useLayout.getState().restaurar()).not.toThrow()
  })
})

describe('tamanho e posição', () => {
  it('largura mínima 320, padrão 400, altura até 90% da tela', () => {
    expect(LARGURA_MIN).toBe(320)
    expect(LARGURA_PADRAO).toBe(400)
    expect(useLayout.getState().paineis.interior.w).toBe(400)
    expect(limitarTamanho(100, 50, GRANDE)).toEqual({ w: 320, h: ALTURA_MIN })
    expect(limitarTamanho(5000, 5000, GRANDE)).toEqual({ w: GRANDE.w - BARRA, h: 648 })
    expect(limitarTamanho(500, null, GRANDE).h).toBeNull()
  })

  it('arrastar não tira o painel da tela nem o põe sobre a barra', () => {
    const p = limitarPosicao(-300, -50, 400, GRANDE)
    expect(p).toEqual({ x: BARRA, y: 0 })
    const q = limitarPosicao(9999, 9999, 400, GRANDE)
    expect(q.x).toBeLessThan(GRANDE.w)
    expect(q.y).toBeLessThan(GRANDE.h)
  })

  it('fixar prende na lateral, em altura cheia, lado a lado depois da barra', () => {
    const L = () => useLayout.getState()
    L().abrir('interior')
    L().abrir('linhas')
    L().fixar('interior')
    L().fixar('linhas')
    const r = disposicao(L().paineis, GRANDE, 'meia')
    const [a, b] = ['interior', 'linhas'].map((id) => r.find((x) => x.id === id)!)
    expect(a).toMatchObject({ x: BARRA, y: 0, h: GRANDE.h, fixado: true })
    expect(b.x).toBe(BARRA + a.w)
  })
})

describe('busca de peça', () => {
  const comPn = pecas.find((p) => p.pn_gm?.length)!
  it('acha pelo PN, também com pontos e espaços', () => {
    const pn = comPn.pn_gm![0]
    const r = buscarPecas(pn, pecas)
    expect(r.some((x) => x.id === comPn.id && x.motivo === 'pn' && x.pn === pn)).toBe(true)
    expect(buscarPecas(`${pn.slice(0, 4)}.${pn.slice(4)}`, pecas).some((x) => x.id === comPn.id)).toBe(true)
  })
  it('acha pelo id exato primeiro e pelo nome sem acento', () => {
    expect(buscarPecas(comPn.id, pecas)[0].id).toBe(comPn.id)
    const nome = comPn.nome.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase()
    expect(buscarPecas(nome, pecas).some((x) => x.id === comPn.id)).toBe(true)
  })
  it('consulta vazia ou sem casamento não devolve nada, e o limite vale', () => {
    expect(buscarPecas('   ', pecas)).toEqual([])
    expect(buscarPecas('zzzqqqxxx', pecas)).toEqual([])
    expect(buscarPecas('a', pecas, 3).length).toBeLessThanOrEqual(3)
  })
  it('escolher o resultado seleciona e pede o enquadramento (ver no 3D) e abre o painel da peça', () => {
    const r = buscarPecas(comPn.pn_gm![0], pecas)[0]
    useStore.getState().verNo3D([r.id])
    expect(useStore.getState().selecionada).toBe(r.id)
    expect(useStore.getState().destaque?.ids).toEqual([r.id])
    expect(aberto('peca')).toBe(true)
  })
})

describe('gaveta abaixo de 768 px', () => {
  it('o limite é 768', () => {
    expect(estreito({ w: 767, h: 800 })).toBe(true)
    expect(estreito({ w: 768, h: 800 })).toBe(false)
  })

  it('o painel vira gaveta de largura cheia, apoiada na barra de baixo, em meia tela', () => {
    const L = () => useLayout.getState()
    L().abrir('interior')
    L().fixar('interior')
    const [r] = disposicao(L().paineis, CELULAR, 'meia')
    expect(r).toMatchObject({ x: 0, w: CELULAR.w, fixado: false })
    expect(r.h).toBe(alturaGaveta('meia', CELULAR))
    expect(r.h! + BARRA_H).toBeCloseTo(CELULAR.h / 2 + BARRA_H / 2, 0)
    expect(r.y + r.h!).toBe(CELULAR.h - BARRA_H)
  })

  it('arrastada para cima encaixa em tela cheia; para baixo, em meia tela', () => {
    const cheia = alturaGaveta('cheia', CELULAR)
    expect(cheia).toBe(CELULAR.h - BARRA_H)
    expect(encaixeDaGaveta(cheia - 40, CELULAR)).toBe('cheia')
    expect(encaixeDaGaveta(alturaGaveta('meia', CELULAR) + 20, CELULAR)).toBe('meia')
    useLayout.getState().abrir('interior')
    useLayout.getState().setGaveta('cheia')
    expect(disposicao(useLayout.getState().paineis, CELULAR, useLayout.getState().gaveta)[0].h).toBe(cheia)
  })

  it('vários painéis abertos: só o da frente tem a gaveta (o resto fica oculto pelo contêiner)', () => {
    const L = () => useLayout.getState()
    L().abrir('interior')
    L().abrir('linhas')
    expect(disposicao(L().paineis, CELULAR, 'meia').length).toBe(2)
    expect(painelDaFrente(L().paineis)).toBe('linhas')
  })
})
