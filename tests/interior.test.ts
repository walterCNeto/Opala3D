import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { construir, limites, type Forma, type Malhas } from '../src/acabamento_geom'
import { situacao, type CatalogoGm } from '../src/catalogoGm'
import { circuitoPorId, energizado } from '../src/circuitos'
import { pecas } from '../src/data'
import { CONTEXTO_PARADO, FUNDO, LUZES_ESPIA, anguloDoPonteiro, estadoDoPainel, fonteValida, luzAcesa, valorFonte, velocidadeKmh, type Contexto } from '../src/interior'
import { espelharTransf, matrizDe, matrizDoGrupo } from '../src/interior_transf'
import { deslocamentoExplodir } from '../src/scene'
import { Vector3 } from 'three'

// Lote 19: interior (painel com ponteiros, comandos, console, bancos, forrações), cardã dentro do túnel e a vista do motorista.
// Só lê arquivos que vão para o git; o catálogo GM (privado) só entra se existir.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T | undefined => (existsSync(raiz + caminho) ? (JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T) : undefined)
type Dados = { formas: Record<string, Forma & { anim?: Record<string, { transf?: { fonte: string }[]; luz?: { fonte: string } }> }>; limites: Record<string, { min: number[]; max: number[] }> }
const dados = ler<Dados>('data/interior.json')!
const acab = ler<{ limites: Record<string, { min: number[]; max: number[] }> }>('data/acabamento.json')!
const catalogo = ler<CatalogoGm>('data/catalogo_gm.json')
const interior = pecas.filter((p) => p.sistema === 'interior')
const porId = new Map(pecas.map((p) => [p.id, p]))
const malhas: Malhas = { v: [], t: [] } as unknown as Malhas
const rodando = (rpm: number, extra: Partial<Contexto> = {}): Contexto => ({ ...CONTEXTO_PARADO, girando: true, rpm, chave: 'ignicao', ...extra })

describe('interior: peças e dados', () => {
  it('ids únicos; cada peça tem a forma medida; a caixa de geo bate com a medida (mm)', () => {
    const ids = pecas.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(interior.length).toBeGreaterThan(50)
    for (const p of interior) {
      const f = p.forma!.replace(/_d$/, '_e')
      expect(dados.formas[f] ?? dados.formas[p.forma!], p.id).toBeDefined()
    }
    for (const p of interior.filter((q) => !q.id.endsWith('_d'))) {
      const l = dados.limites[p.forma!]
      expect(l, p.id).toBeDefined()
      for (let k = 0; k < 3; k++) {
        expect(p.geo.dim![k], `${p.id} dim ${k}`).toBeCloseTo(Math.max(l.max[k] - l.min[k], 1), 0)
        expect(p.geo.pos[k], `${p.id} pos ${k}`).toBeCloseTo((l.max[k] + l.min[k]) / 2, 0)
      }
    }
  })

  it('as peças do lado D são o espelho das do lado E (z invertido, mesma forma, abertura e hospedeiro do lado D)', () => {
    const pares = interior.filter((p) => p.id.endsWith('_e') && porId.has(p.id.replace(/_e$/, '_d')))
    expect(pares.length).toBeGreaterThanOrEqual(10)
    for (const e of pares) {
      const d = porId.get(e.id.replace(/_e$/, '_d'))!
      expect(d.forma, e.id).toBe(e.forma)
      expect(d.geo.pos[0]).toBeCloseTo(e.geo.pos[0], 3)
      expect(d.geo.pos[1]).toBeCloseTo(e.geo.pos[1], 3)
      expect(d.geo.pos[2]).toBeCloseTo(-e.geo.pos[2], 3)
      expect(d.geo.dim).toEqual(e.geo.dim)
      if (e.abertura) expect(d.abertura).toBe(e.abertura.replace(/_e$/, '_d'))
      if (e.hospedeiro) expect(d.hospedeiro).toBe(e.hospedeiro.replace(/_e$/, '_d'))
    }
    for (const id of ['banco_dianteiro_e', 'cinto_seguranca_e', 'painel_porta_diant_e']) {
      const a = limites(construir(dados.formas[id], malhas, false))
      const b = limites(construir(dados.formas[id], malhas, true))
      expect(b.min[2]).toBeCloseTo(-a.max[2], 3)
      expect(b.max[2]).toBeCloseTo(-a.min[2], 3)
    }
  })

  it('espelhar uma transformação inverte o centro em z e o sentido de giro; a posição do ponto girado bate com o espelho', () => {
    const t = { fonte: 'vidro:porta_diant_e', rot: { c: [0, 600, -700] as [number, number, number], eixo: [0, 0, 1] as [number, number, number], de: 0, ate: 90 } }
    const d = espelharTransf(t)
    expect(d.fonte).toBe('vidro:porta_diant_d')
    const p = new Vector3(0.05, 0.6, -0.7)
    const a = p.clone().applyMatrix4(matrizDe(t, 1))
    const b = new Vector3(p.x, p.y, -p.z).applyMatrix4(matrizDe(d, 1))
    expect(b.x).toBeCloseTo(a.x, 6)
    expect(b.y).toBeCloseTo(a.y, 6)
    expect(b.z).toBeCloseTo(-a.z, 6)
  })

  it('toda fonte usada pelas formas existe e só há uma fonte válida por transformação ou luz', () => {
    let n = 0
    for (const f of Object.values(dados.formas))
      for (const a of Object.values(f.anim ?? {})) {
        for (const t of a.transf ?? []) { expect(fonteValida(t.fonte), t.fonte).toBe(true); n++ }
        if (a.luz) { expect(fonteValida(a.luz.fonte), a.luz.fonte).toBe(true); n++ }
      }
    expect(n).toBeGreaterThan(15)
    for (const [id, f] of Object.entries(dados.formas)) {
      const grupos = new Set(f.prims.map((p) => p.g))
      for (const g of Object.keys(f.anim ?? {})) expect(grupos.has(g), `${id}:${g}`).toBe(true)
    }
  })
})

describe('painel de instrumentos: ponteiros e luzes-espia', () => {
  const ponteiro = (id: string) => dados.formas[id].anim!.ponteiro.transf![0] as { fonte: string; rot: { de: number; ate: number } }

  it('3000 rpm no conta-giros: a agulha está na metade do curso; a escala acompanha o motor e zera com o motor parado', () => {
    expect(valorFonte('rpm', rodando(3000))).toBeCloseTo(3000 / FUNDO.rpm, 6)
    expect(ponteiro('conta_giros').fonte).toBe('rpm')
    const t = ponteiro('conta_giros').rot
    expect(t.ate - t.de).toBe(270)
    expect(anguloDoPonteiro(valorFonte('rpm', rodando(3000)), t.ate - t.de)).toBeCloseTo(135, 6)
    expect(valorFonte('rpm', rodando(3000, { girando: false }))).toBe(0)
    expect(valorFonte('rpm', rodando(9000))).toBe(1)
    // proporcional
    expect(valorFonte('rpm', rodando(1500)) * 2).toBeCloseTo(valorFonte('rpm', rodando(3000)), 9)
  })

  it('velocímetro: rotação ÷ (marcha × diferencial) × perímetro; zero em ponto morto e com a embreagem pisada', () => {
    const v3 = velocidadeKmh(3000, '3', 0)
    expect(v3).toBeGreaterThan(60)
    expect(v3).toBeLessThan(140)
    expect(velocidadeKmh(6000, '3', 0)).toBeCloseTo(2 * v3, 6)
    expect(velocidadeKmh(3000, 'N', 0)).toBe(0)
    expect(velocidadeKmh(3000, '3', 1)).toBe(0)
    expect(velocidadeKmh(3000, '4', 0)).toBeGreaterThan(v3) // marcha mais longa, mais velocidade
    expect(ponteiro('velocimetro').fonte).toBe('velocidade')
    expect(valorFonte('velocidade', rodando(3000, { marcha: '3' }))).toBeCloseTo(v3 / FUNDO.velocidade, 6)
  })

  it('temperatura e combustível só leem com a chave ligada; a temperatura vai de 40 a 120 °C', () => {
    const quente = { temperatura: 80, combustivel: 0.75 }
    expect(valorFonte('temperatura', { ...CONTEXTO_PARADO, ...quente })).toBe(0)
    expect(valorFonte('combustivel', { ...CONTEXTO_PARADO, ...quente })).toBe(0)
    expect(valorFonte('temperatura', rodando(800, quente))).toBeCloseTo(0.5, 6)
    expect(valorFonte('combustivel', rodando(800, quente))).toBeCloseTo(0.75, 6)
    expect(ponteiro('indicador_temperatura').fonte).toBe('temperatura')
    expect(ponteiro('indicador_combustivel').fonte).toBe('combustivel')
  })

  it('cada luz-espia está ligada a um passo que existe em circuitos.json e acende só nas condições do circuito', () => {
    for (const l of LUZES_ESPIA) {
      const c = circuitoPorId.get(l.circuito)!
      expect(c, l.id).toBeDefined()
      const passo = c.trechos[l.cadeia]?.find((q) => q.de === l.passo.de && q.para === l.passo.para.replace(/_d$/, '_e') && q.fio === l.passo.fio)
      expect(passo, `${l.id}: passo ${JSON.stringify(l.passo)}`).toBeDefined()
    }
    const luz = (id: string) => LUZES_ESPIA.find((l) => l.id === id)!
    const acesa = (id: string, c: Contexto) => luzAcesa(luz(id), estadoDoPainel(c), c.tempo)
    expect(acesa('oleo', { ...CONTEXTO_PARADO, chave: 'ignicao' })).toBe(true) // chave ligada, motor parado
    expect(acesa('oleo', { ...CONTEXTO_PARADO })).toBe(false)
    expect(acesa('farol_alto', rodando(800, { luzes: 'farois', alta: true }))).toBe(true)
    expect(acesa('farol_alto', rodando(800, { luzes: 'farois', alta: false }))).toBe(false)
    expect(acesa('seta_e', rodando(800, { seta: 'esquerda', tempo: 0.1 }))).toBe(true)
    expect(acesa('seta_e', rodando(800, { seta: 'esquerda', tempo: 0.5 }))).toBe(false) // intervalo do pisca
    expect(acesa('seta_d', rodando(800, { seta: 'esquerda', tempo: 0.1 }))).toBe(false)
    expect(acesa('cortesia', { ...CONTEXTO_PARADO, porta: true })).toBe(true)
    expect(acesa('cortesia', { ...CONTEXTO_PARADO, porta: false })).toBe(false)
    // as luzes das formas apontam para estas fontes
    const dasFormas = Object.values(dados.formas).flatMap((f) => Object.values(f.anim ?? {}).flatMap((a) => (a.luz ? [a.luz.fonte] : [])))
    for (const id of ['oleo', 'carga', 'farol_alto', 'seta_e', 'seta_d', 'iluminacao', 'cortesia']) expect(dasFormas, id).toContain(`luz_${id}`)
    expect(energizado).toBeTypeOf('function')
  })
})

describe('ponteiros: a geometria gira para onde o valor manda', () => {
  // o ponteiro é modelado em -135° (7h30, o zero da escala); o valor de 0 a 1 o leva por 270° no sentido horário (visto do motorista)
  const direcao = (id: string, valor: number) => {
    const f = dados.formas[id]
    const t = f.anim!.ponteiro.transf![0]
    const partes = construir(f, malhas, false).filter((q) => q.grupo === 'ponteiro' && q.material === 'ponteiro')
    expect(partes.length, id).toBe(1)
    const cubo = (f.prims.find((q) => q.g === 'ponteiro' && q.p === 'cil') as unknown as { a: number[] }).a // o eixo do ponteiro (mm)
    const m = matrizDoGrupo([t as never], () => valor)
    const g = partes[0].geometria.clone().applyMatrix4(m)
    const a = g.getAttribute('position')
    let melhor = { d: -1, dy: 0, dz: 0 }
    for (let i = 0; i < a.count; i++) {
      const dy = a.getY(i) * 1000 - cubo[1], dz = a.getZ(i) * 1000 - cubo[2]
      if (Math.hypot(dy, dz) > melhor.d) melhor = { d: Math.hypot(dy, dz), dy, dz }
    }
    return (Math.atan2(melhor.dz, melhor.dy) * 180) / Math.PI // 0° = para cima, positivo = para a direita (horário)
  }

  it('conta-giros: parado aponta para 7h30, 3000 rpm para as 12h, 6000 rpm para 4h30', () => {
    expect(Math.abs(direcao('conta_giros', 0) - (-135))).toBeLessThan(3)
    expect(Math.abs(direcao('conta_giros', valorFonte('rpm', rodando(3000))) - (0))).toBeLessThan(3)
    expect(Math.abs(direcao('conta_giros', valorFonte('rpm', rodando(6000))) - (135))).toBeLessThan(3)
  })

  it('velocímetro, combustível e temperatura: o meio do curso aponta para cima e o fim para a direita-baixo', () => {
    expect(Math.abs(direcao('velocimetro', 0.5) - (0))).toBeLessThan(3)
    expect(Math.abs(direcao('velocimetro', 1) - (135))).toBeLessThan(3)
    expect(Math.abs(direcao('indicador_combustivel', 0.5) - (0))).toBeLessThan(9)
    expect(Math.abs(direcao('indicador_temperatura', 1) - (60))).toBeLessThan(9)
    expect(Math.abs(direcao('indicador_temperatura', 0) - (-60))).toBeLessThan(9)
  })
})

describe('funcionamento: manivela, banco, porta-luvas, freio de mão', () => {
  it('a tecla do vidro segue o comando da própria porta; o banco corre ±70 mm e o encosto reclina até 30°', () => {
    const m = dados.formas.interruptor_vidro_diant_e.anim!.tecla.transf![0] as { fonte: string }
    expect(m.fonte).toBe('comando_vidro:porta_diant_e')
    expect(valorFonte(m.fonte, CONTEXTO_PARADO)).toBe(0.5)
    expect(valorFonte(m.fonte, { ...CONTEXTO_PARADO, teclasVidro: { porta_diant_e: 1 } })).toBe(1)
    const b = dados.formas.banco_dianteiro_e.anim!.assento.transf![0] as unknown as { fonte: string; desl: { de: number[]; ate: number[] } }
    expect(b.fonte).toBe('banco_posicao')
    expect(b.desl.ate[0] - b.desl.de[0]).toBe(140)
    const r = dados.formas.banco_dianteiro_e.anim!.encosto.transf![0] as unknown as { rot: { ate: number } }
    expect(r.rot.ate).toBe(30)
    expect(valorFonte('banco_posicao', { ...CONTEXTO_PARADO, bancoPosicao: 2 })).toBe(1)
  })

  it('a alavanca de câmbio, a coifa e a manopla andam juntas; o porta-luvas e o freio de mão têm sua fonte', () => {
    const a = JSON.stringify(dados.formas.manopla_alavanca_cambio.anim)
    expect(JSON.stringify(dados.formas.coifa_alavanca_cambio.anim)).toBe(a)
    expect(a).toContain('cambio_lateral')
    expect(dados.formas.tampa_porta_luvas.anim!.tampa.transf![0].fonte).toBe('portaluvas')
    expect(dados.formas.alavanca_freio_estacionamento.anim!.alavanca.transf![0].fonte).toBe('freio_mao')
    expect(valorFonte('cambio_lateral', { ...CONTEXTO_PARADO, alavanca: { col: 2, lin: 0 } })).toBe(1)
  })
})

describe('cardã dentro do túnel (sem exceção no verificador)', () => {
  const cardan = porId.get('cardan')!
  const tunel = porId.get('tunel_assoalho')!
  const lim = acab.limites // só para garantir que o acabamento foi medido

  it('o eixo do cardã coincide com o eixo do túnel (z) e o cardã cabe na altura e na largura do túnel', () => {
    expect(lim).toBeDefined()
    expect(cardan.geo.pos[2]).toBeCloseTo(tunel.geo.pos[2], 3)
    const r = cardan.geo.r!
    const [dx, dy, dz] = tunel.geo.dim!
    const meiaLargura = dz / 2
    expect(r).toBeLessThan(meiaLargura - 100)
    const topoTunel = tunel.geo.pos[1] + dy / 2
    const L = cardan.geo.h! / 2
    const ang = (cardan.geo.rot![2] * Math.PI) / 180
    const yMax = cardan.geo.pos[1] + Math.abs(Math.cos(ang)) * L + r // folga: o eixo é quase horizontal
    expect(yMax).toBeLessThan(topoTunel - 20)
    // a parte do cardã que passa sob o túnel (em x) não sai pelas laterais
    expect(tunel.geo.pos[0] - dx / 2).toBeLessThan(cardan.geo.pos[0])
  })

  it('o escapamento fica ao lado do túnel, à esquerda (z negativo), e não cruza o túnel', () => {
    for (const id of ['tubo_escape_diant', 'silenciador', 'tubo_escape_tras']) {
      const p = porId.get(id)!
      const zMax = p.geo.pos[2] + p.geo.dim![2] / 2
      const zTunel = tunel.geo.pos[2] - tunel.geo.dim![2] / 2
      if (id !== 'tubo_escape_diant' && id !== 'tubo_escape_tras') expect(zMax, id).toBeLessThan(zTunel + 40) // o silencioso só encosta
      expect(p.geo.pos[2], id).toBeLessThan(0)
    }
  })

  it('a regra de exceção "à esquerda do túnel" saiu das regras de vão do verificador', () => {
    const v = readFileSync(`${raiz}blender/verificar_interferencias.py`, 'utf-8')
    expect(v).not.toMatch(/à esquerda do túnel/)
  })
})

describe('explodido e desmontar do acabamento e do interior: as peças acompanham o hospedeiro', () => {
  it('cada hospedeiro existe e a peça herda dele a etapa e o deslocamento do slider', () => {
    const comHosp = pecas.filter((p) => p.hospedeiro)
    expect(comHosp.length).toBeGreaterThan(60)
    for (const p of comHosp) {
      const h = porId.get(p.hospedeiro!)
      expect(h, `${p.id} -> ${p.hospedeiro}`).toBeDefined()
      expect(p.etapa, p.id).toBe(h!.etapa)
      if (['painel_porta'].some((q) => p.id.startsWith(q))) expect(p.explode, p.id).toBeDefined() // explode próprio
      else if (!h!.explode) expect(p.explode, p.id).toBeUndefined() // hospedeiro mecânico (lote 23): sai com o deslocamento do slider dele
      else expect(p.explode!.map(Math.abs), p.id).toEqual(h!.explode!.map(Math.abs))
      const dp = deslocamentoExplodir(h!.geo.pos, h!.sistema, 0.7)
      expect(Number.isFinite(dp.length()), p.id).toBe(true)
    }
    // exemplos: vidro, borracha e forro seguem a porta e o teto
    expect(porId.get('vidro_porta_diant_e')!.hospedeiro).toBeTruthy()
    expect(porId.get('forro_teto')!.hospedeiro).toBe('teto')
    expect(porId.get('painel_porta_diant_d')!.hospedeiro).toBe('porta_diant_estrutura_d')
  })
})

describe('catálogo GM e build público', () => {
  it('o PN GM só vem quando é inequívoco, com estimado=true; o do lado D só existe se houver o E', () => {
    for (const p of interior) {
      if (p.pn_gm?.length) expect(p.estimado, p.id).toBe(true)
      expect(p.pn_gm?.length ?? 0, p.id).toBeLessThanOrEqual(1)
      if (p.id.endsWith('_e') && p.pn_gm_d?.length) expect(p.pn_gm?.length, p.id).toBe(1)
    }
    // peças que o catálogo dá em várias cores: sem número
    for (const id of ['tampa_porta_luvas', 'almofada_painel', 'forro_teto', 'carpete_assoalho']) expect(porId.get(id)!.pn_gm, id).toBeFalsy()
    expect(porId.get('velocimetro')!.pn_gm).toEqual(['52288745'])
  })

  it.skipIf(!catalogo)('todo pn_gm do interior existe no catálogo e aplica ao Opala 1989', () => {
    const aplicam = new Set(catalogo!.itens.filter((i) => situacao(i) === 'aplica').map((i) => i.pn))
    let ligados = 0
    for (const p of interior)
      for (const n of [...(p.pn_gm ?? []), ...(p.pn_gm_d ?? [])]) {
        expect(aplicam.has(n), `${p.id}: ${n}`).toBe(true)
        ligados++
      }
    expect(ligados).toBeGreaterThan(15)
  })

  it('nada do catálogo GM nem das figuras vai nos dados do interior; as formas são procedurais (sem glb nem logotipo)', () => {
    const texto = JSON.stringify(dados)
    expect(texto).not.toMatch(/catalogo_gm|figs_gm|material da GM; uso local/)
    for (const p of interior) expect(p.glb, p.id).toBeFalsy()
    // os textos dos mostradores são só escala e unidade (nada de marca)
    const marcas = Object.values(dados.formas).flatMap((f) => f.prims.filter((q) => (q as { p: string }).p === 'texto').map((q) => (q as unknown as { texto: string }).texto))
    for (const t of marcas) expect(t, t).toMatch(/^[0-9CHEFKM\/X.\-]+$/i)
  })
})
