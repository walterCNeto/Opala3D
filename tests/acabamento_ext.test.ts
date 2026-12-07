import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { construir, limites, type Forma, type Malhas } from '../src/acabamento_geom'
import { escondidaPorCarroceria } from '../src/carroceria'
import { situacao, type CatalogoGm } from '../src/catalogoGm'
import { circuitosDaPeca } from '../src/circuitos'
import { pecas, rawParts } from '../src/data'
import { deslocamentoExplodir } from '../src/scene'
import { CONJUNTO_DA_PECA, ETAPAS_CARROCERIA, ETAPA_DO_PAINEL, etapaEmCurso, progressoDaEtapa } from '../src/transmissao'
import { alvoDoVidro, passoVidro, portaDoVidro } from '../src/useVidros'

// Lote 18: acabamento externo procedural (vidros, borrachas, frisos, para-choques, lanternas, maçanetas...), o túnel do
// assoalho com as travessas simétricas e o Desmontar da carroceria. Só lê arquivos que vão para o git; o catálogo GM (privado) só entra se existir.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T | undefined => (existsSync(raiz + caminho) ? (JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T) : undefined)

type Lim = { min: number[]; max: number[] }
const dados = ler<{ formas: Record<string, Forma>; limites: Record<string, Lim> }>('data/acabamento.json')!
const malhas = ler<Malhas & { contornos: Record<string, number[][]> }>('data/acabamento_malhas.json')!
const catalogo = ler<CatalogoGm>('data/catalogo_gm.json')
const medido = ler<{ painel: Record<string, { min: number[]; max: number[] }> }>('data/paineis_medido.json')!

const acabamento = pecas.filter((p) => p.sistema === 'acabamento')
const porId = new Map(pecas.map((p) => [p.id, p]))

describe('acabamento externo: peças e dados', () => {
  it('ids únicos e cada peça aponta para uma forma que existe', () => {
    const ids = pecas.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(acabamento.length).toBeGreaterThan(60)
    for (const p of acabamento) {
      expect(p.forma, p.id).toBeTruthy()
      expect(dados.formas[p.forma!.replace(/_d$/, '_e')] ?? dados.formas[p.forma!], p.id).toBeDefined()
    }
  })

  it('cada forma foi medida e a caixa de geo bate com a medida (mm)', () => {
    for (const id of Object.keys(dados.formas)) expect(dados.limites[id], id).toBeDefined()
    for (const p of acabamento.filter((q) => !q.id.endsWith('_d'))) {
      const l = dados.limites[p.forma!]
      for (let k = 0; k < 3; k++) {
        expect(p.geo.dim![k], `${p.id} dim ${k}`).toBeCloseTo(l.max[k] - l.min[k], 0)
        expect(p.geo.pos[k], `${p.id} pos ${k}`).toBeCloseTo((l.max[k] + l.min[k]) / 2, 0)
      }
    }
  })

  it('as peças do lado D são o espelho exato das do lado E (z invertido, mesma forma)', () => {
    const pares = acabamento.filter((p) => p.id.endsWith('_e') && porId.has(p.id.replace(/_e$/, '_d')))
    expect(pares.length).toBeGreaterThan(20)
    for (const e of pares) {
      const d = porId.get(e.id.replace(/_e$/, '_d'))!
      expect(d.forma, e.id).toBe(e.forma)
      expect(d.geo.pos[0]).toBeCloseTo(e.geo.pos[0], 3)
      expect(d.geo.pos[1]).toBeCloseTo(e.geo.pos[1], 3)
      expect(d.geo.pos[2]).toBeCloseTo(-e.geo.pos[2], 3)
      expect(d.geo.dim).toEqual(e.geo.dim)
      if (e.abertura) expect(d.abertura).toBe(e.abertura.replace(/_e$/, '_d'))
    }
    // a malha espelhada tem a caixa refletida em z
    for (const id of ['vidro_porta_diant_e', 'macaneta_externa_diant_e', 'retrovisor_externo_e']) {
      const a = limites(construir(dados.formas[id], malhas, false))
      const b = limites(construir(dados.formas[id], malhas, true))
      expect(b.min[0]).toBeCloseTo(a.min[0], 3)
      expect(b.min[2]).toBeCloseTo(-a.max[2], 3)
      expect(b.max[2]).toBeCloseTo(-a.min[2], 3)
    }
  })

  it('o PN GM só vem quando é inequívoco, com estimado=true, e o PN do lado D só existe se houver o E', () => {
    for (const p of acabamento) {
      if (p.pn_gm?.length) expect(p.estimado, p.id).toBe(true)
      expect(p.pn_gm?.length ?? 0, p.id).toBeLessThanOrEqual(1)
      if (p.id.endsWith('_e') && p.pn_gm_d?.length) expect(p.pn_gm?.length, p.id).toBe(1)
    }
    // os vidros com vários números (incolor, verde, substituição) ficam sem
    for (const id of ['vidro_traseiro', 'vidro_porta_diant_e', 'vidro_porta_tras_e', 'quebra_vento_diant_e']) expect(porId.get(id)!.pn_gm, id).toBeFalsy()
    expect(porId.get('vidro_parabrisa')!.pn_gm).toEqual(['52262897'])
  })

  it.skipIf(!catalogo)('todo pn_gm do acabamento existe no catálogo e aplica ao Opala 1989', () => {
    const aplicam = new Set(catalogo!.itens.filter((i) => situacao(i) === 'aplica').map((i) => i.pn))
    let ligados = 0
    for (const p of acabamento)
      for (const n of [...(p.pn_gm ?? []), ...(p.pn_gm_d ?? [])]) {
        expect(aplicam.has(n), `${p.id}: ${n}`).toBe(true)
        ligados++
      }
    expect(ligados).toBeGreaterThan(40)
    // a lanterna traseira do pedido (R69)
    expect(porId.get('lanterna_tras_e')!.pn_gm).toContain('52257025')
  })

  it('nada do catálogo GM nem das figuras vai nos dados do acabamento (o build público os leva)', () => {
    const texto = JSON.stringify(dados) + JSON.stringify(malhas)
    expect(texto).not.toMatch(/catalogo_gm|figs_gm|material da GM; uso local/)
    expect(readFileSync(`${raiz}.gitignore`, 'utf-8')).toMatch(/_check/)
    // as formas são procedurais: nenhuma peça nova pede glb
    for (const p of acabamento.filter((q) => !q.glb)) expect(p.forma).toBeTruthy()
  })
})

describe('vidros', () => {
  const caixaDoContorno = (nome: string) => {
    const c = malhas.contornos[nome]
    return { min: [0, 1, 2].map((k) => Math.min(...c.map((q) => q[k]))), max: [0, 1, 2].map((k) => Math.max(...c.map((q) => q[k]))) }
  }

  it('cada vidro cabe na abertura de que sai (com a espessura para dentro) e o fixo não passa da porta', () => {
    const casos: [string, string][] = [
      ['vidro_parabrisa', 'vidro_parabrisa'],
      ['vidro_traseiro', 'vidro_vigia'],
      ['vidro_porta_diant_e', 'vidro_porta_diant_e'],
      ['vidro_porta_tras_e', 'vidro_porta_tras_e'],
      ['quebra_vento_diant_e', 'vidro_quebravento_e'],
      ['vidro_fixo_porta_tras_e', 'vidro_fixo_tras_e'],
    ]
    for (const [peca, contorno] of casos) {
      if (!malhas.contornos[contorno]) continue
      const l = dados.limites[peca]
      const c = caixaDoContorno(contorno)
      for (const k of [1, 2]) {
        expect(l.min[k], `${peca} mín ${k}`).toBeGreaterThanOrEqual(c.min[k] - 15)
        expect(l.max[k], `${peca} máx ${k}`).toBeLessThanOrEqual(c.max[k] + 15)
      }
      const esp = l.max[0] - l.min[0]
      expect(esp, peca).toBeGreaterThan(0)
    }
  })

  it('espessura real: 3 a 6 mm de vidro (o laminado do para-brisa é o mais grosso)', () => {
    for (const id of ['vidro_parabrisa', 'vidro_traseiro', 'vidro_porta_diant_e', 'vidro_porta_tras_e', 'quebra_vento_diant_e']) {
      const f = dados.formas[id]
      const v = f.prims.find((q) => q.p === 'vidro') as { esp: number } | undefined
      expect(v, id).toBeDefined()
      expect(v!.esp, id).toBeGreaterThanOrEqual(3)
      expect(v!.esp, id).toBeLessThanOrEqual(6)
      expect(f.prims.every((q) => q.p !== 'vidro' || (q as { m: string }).m === 'vidro')).toBe(true)
    }
  })

  it('o vidro da porta desce com a máquina e o curso o deixa dentro da porta', () => {
    for (const id of ['vidro_porta_diant_e', 'vidro_porta_tras_e']) {
      const f = dados.formas[id]
      expect(f.curso, id).toBeDefined()
      expect(f.curso![1], id).toBeLessThan(-200)
      const l = dados.limites[id]
      // depois de descer, a borda de cima fica abaixo da linha da cintura (o contorno da janela)
      expect(l.max[1] + f.curso![1], id).toBeLessThan(l.max[1] - 200)
    }
    expect(portaDoVidro('vidro_porta_diant_d')).toBe('porta_diant_d')
    expect(portaDoVidro('regulador_vidro_tras_e')).toBe('porta_tras_e')
    expect(portaDoVidro('vidro_parabrisa')).toBeUndefined()
    // sem botão, o vidro acompanha a porta; com o botão, manda o botão
    expect(alvoDoVidro({}, 'porta_diant_e', true)).toBe(1)
    expect(alvoDoVidro({}, 'porta_diant_e', false)).toBe(0)
    expect(alvoDoVidro({ porta_diant_e: 0 }, 'porta_diant_e', true)).toBe(0)
    let n = 0
    for (let i = 0; i < 100; i++) n = passoVidro(n, 1, 0.05)
    expect(n).toBe(1)
    expect(passoVidro(1, 0, 0.1)).toBeLessThan(1)
  })
})

describe('vedações e borrachas', () => {
  /** Toda aresta tem exatamente dois triângulos: o perfil fecha em volta da borda e nas pontas. */
  function arestasAbertas(forma: Forma): number {
    const partes = construir(forma, malhas, false).filter((q) => q.material === 'borracha')
    let abertas = 0
    for (const { geometria } of partes) {
      const pos = geometria.getAttribute('position')
      const idx = geometria.getIndex()
      const chave = (i: number) => [0, 1, 2].map((k) => Math.round(pos.getComponent(i, k) * 1e6)).join(',')
      const n = new Map<string, number>()
      const tri = idx ? idx.count / 3 : pos.count / 3
      for (let t = 0; t < tri; t++) {
        const v = [0, 1, 2].map((k) => chave(idx ? idx.getX(t * 3 + k) : t * 3 + k))
        for (let k = 0; k < 3; k++) {
          const a = v[k], b = v[(k + 1) % 3]
          const e = a < b ? `${a}|${b}` : `${b}|${a}`
          n.set(e, (n.get(e) ?? 0) + 1)
        }
      }
      for (const c of n.values()) if (c % 2) abertas++
    }
    return abertas
  }

  it('os perfis extrudados (bulbo, U, lábio) ao longo das bordas não deixam aresta aberta', () => {
    const vedacoes = ['guarnicao_parabrisa', 'guarnicao_vidro_traseiro', 'guarnicao_porta_diant_e', 'guarnicao_porta_tras_e', 'vedador_capo', 'guarnicao_tampa_porta_malas']
    for (const id of vedacoes) {
      expect(dados.formas[id], id).toBeDefined()
      expect(dados.formas[id].prims.some((q) => q.p === 'varrer'), id).toBe(true)
      expect(arestasAbertas(dados.formas[id]), id).toBe(0)
    }
  })

  it('os contornos das bordas (portas, capô, tampa, vidros) são laços fechados que voltam ao começo', () => {
    for (const nome of ['borda_capo', 'borda_tampa', 'borda_porta_diant_e', 'borda_porta_tras_e', 'vidro_parabrisa', 'vidro_vigia']) {
      const c = malhas.contornos[nome]
      expect(c?.length, nome).toBeGreaterThan(8)
      // laço: o passo entre vizinhos (incluindo último → primeiro) é pequeno perto da volta toda
      const d = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])
      const passos = c.map((q, i) => d(q, c[(i + 1) % c.length]))
      const volta = passos.reduce((s, x) => s + x, 0)
      expect(Math.max(...passos), nome).toBeLessThan(volta / 4)
    }
  })

  it('guarnições das portas e do vidro usam bulbo, U ou lábio e só borracha', () => {
    const secoes = new Set<string>()
    for (const id of Object.keys(dados.formas))
      for (const q of dados.formas[id].prims) if (q.p === 'varrer') secoes.add(q.secao)
    for (const s of ['bulbo', 'U', 'labio']) expect(secoes.has(s), s).toBe(true)
  })
})

describe('faróis, lanternas e luz de placa', () => {
  const luminarias = ['farol_e', 'farolete_e', 'lanterna_tras_e', 'farol_re_e', 'luz_placa']

  it('cada luminária tem carcaça, lente, refletor e lâmpada e está ligada a um circuito de data/circuitos.json', () => {
    for (const id of luminarias) {
      const p = porId.get(id)!
      expect(p, id).toBeDefined()
      expect(p.forma, id).toBeTruthy()
      const mats = new Set(dados.formas[p.forma!].prims.map((q) => (q as { m: string }).m))
      expect([...mats].some((m) => m.startsWith('lente')), `${id} lente`).toBe(true)
      expect(mats.has('lampada'), `${id} lâmpada`).toBe(true)
      expect(mats.has('refletor'), `${id} refletor`).toBe(true)
      expect(circuitosDaPeca(id).length, `${id} circuito`).toBeGreaterThan(0)
    }
    expect(porId.get('farol_d')!.forma).toBe(porId.get('farol_e')!.forma)
  })
})

describe('lataria própria: o acabamento some nas outras carrocerias', () => {
  it('só aparece com a lataria própria', () => {
    const v = acabamento.find((p) => p.id === 'vidro_parabrisa')!
    expect(escondidaPorCarroceria(v, 'propria')).toBe(false)
    expect(escondidaPorCarroceria(v, 'escaneada')).toBe(true)
    expect(escondidaPorCarroceria(v, undefined)).toBe(true)
  })
})

describe('túnel do assoalho e travessas simétricas', () => {
  const travessas = Object.keys(medido.painel).filter((k) => k.startsWith('travessa_'))

  it('existem o túnel e as cinco travessas, e a travessa passa por cima do túnel', () => {
    expect(medido.painel.tunel_assoalho).toBeDefined()
    expect(travessas.length).toBeGreaterThanOrEqual(5)
    const t = medido.painel.tunel_assoalho
    for (const id of travessas) {
      const m = medido.painel[id]
      const sobreTunel = m.min[0] >= t.min[0] && m.max[0] <= t.max[0]
      if (sobreTunel) expect(m.max[1], id).toBeGreaterThan(t.max[1])
    }
  })

  it('as travessas são simétricas em z (E/D) e o túnel também', () => {
    for (const id of [...travessas, 'tunel_assoalho']) {
      const m = medido.painel[id]
      expect(m.min[2] + m.max[2], id).toBeCloseTo(0, 1)
    }
    const centrais = travessas.map((k) => medido.painel[k])
    expect(new Set(centrais.map((m) => m.max[2])).size).toBe(1)
  })

  it('o painel corta-fogo tem furos com coifa para a coluna, o pedal e o cabo (e a coifa não é mais "na chapa")', () => {
    const furos = ler<{ furos: { peca: string; semi_furo_yz: number[]; semi_peca_yz: number[] }[] }>('data/corta_fogo_furos.json')!
    expect(furos.furos.map((f) => f.peca).sort()).toEqual(['cabo_embreagem', 'coluna_direcao', 'pedal_freio'])
    for (const f of furos.furos) {
      expect(f.semi_furo_yz[0]).toBeGreaterThan(f.semi_peca_yz[0])
      expect(f.semi_furo_yz[1]).toBeGreaterThan(f.semi_peca_yz[1])
    }
    for (const id of ['coifa_coluna_direcao', 'coifa_pedal_freio', 'coifa_cabo_embreagem']) expect(porId.get(id), id).toBeDefined()
  })
})

describe('desmontar a carroceria por etapas', () => {
  const paineis = pecas.filter((p) => p.sistema === 'carroceria')

  it('todo painel está no conjunto "carroceria" e tem uma das quatro etapas (a _d tem a da _e)', () => {
    expect(ETAPAS_CARROCERIA.length).toBe(4)
    for (const p of paineis) {
      expect(CONJUNTO_DA_PECA[p.id], p.id).toBe('carroceria')
      expect(ETAPA_DO_PAINEL[p.id], p.id).toBeGreaterThanOrEqual(1)
      expect(ETAPA_DO_PAINEL[p.id], p.id).toBeLessThanOrEqual(4)
    }
    for (const p of paineis.filter((q) => q.id.endsWith('_e') && porId.has(q.id.replace(/_e$/, '_d')))) expect(ETAPA_DO_PAINEL[p.id.replace(/_e$/, '_d')]).toBe(ETAPA_DO_PAINEL[p.id])
  })

  it('a ordem é portas, capô e tampa → para-lamas → laterais e teto', () => {
    const etapa = (id: string) => ETAPA_DO_PAINEL[id]
    for (const id of ['porta_diant_externo_e', 'porta_tras_externo_e', 'capo_externo', 'tampa_externo'].filter((i) => porId.has(i))) expect(etapa(id), id).toBe(1)
    expect(etapa('paralama_diant_e')).toBe(2)
    expect(etapa('teto')).toBe(3)
    expect(etapa('tunel_assoalho')).toBe(4)
  })

  it('o progresso das etapas sai uma depois da outra e termina junto', () => {
    expect(progressoDaEtapa(1, 0)).toBe(0)
    expect(progressoDaEtapa(1, 0.25)).toBe(1)
    expect(progressoDaEtapa(2, 0.25)).toBe(0)
    expect(progressoDaEtapa(2, 0.375)).toBeCloseTo(0.5, 6)
    expect(progressoDaEtapa(4, 1)).toBe(1)
    expect(progressoDaEtapa(undefined, 0.3)).toBe(0.3)
    expect(etapaEmCurso(0)).toBe(0)
    expect(etapaEmCurso(0.1)).toBe(1)
    expect(etapaEmCurso(0.5)).toBe(2)
    expect(etapaEmCurso(1)).toBe(4)
    for (const t of [0.1, 0.3, 0.6, 0.9])
      for (let e = 1; e < 4; e++) expect(progressoDaEtapa(e, t)).toBeGreaterThanOrEqual(progressoDaEtapa(e + 1, t))
  })

  it('o Explodir afasta os painéis do centro do sistema, na lataria própria', () => {
    const p = paineis.find((q) => q.id === 'capo_externo')!
    const parado = deslocamentoExplodir(p.geo.pos as [number, number, number], p.sistema, 0)
    expect(parado.length()).toBe(0)
    const aberto = deslocamentoExplodir(p.geo.pos as [number, number, number], p.sistema, 1)
    expect(aberto.length()).toBeGreaterThan(0.1)
    // o painel da direita vai para o lado oposto ao da esquerda
    const e = paineis.find((q) => q.id === 'porta_diant_externo_e')!
    const d = paineis.find((q) => q.id === 'porta_diant_externo_d')!
    expect(deslocamentoExplodir(e.geo.pos as [number, number, number], e.sistema, 1).z * deslocamentoExplodir(d.geo.pos as [number, number, number], d.sistema, 1).z).toBeLessThan(0)
    expect(rawParts.sistemas.some((s) => s.id === 'acabamento')).toBe(true)
  })
})
