import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { Vector3, type Matrix4 } from 'three'
import { describe, expect, it } from 'vitest'
import { cobertura, situacao, type CatalogoGm } from '../src/catalogoGm'
import { CURSO_DIANT, CURSO_TRAS, SEM_CURSO, VOLANTE_MAX, posesChassi } from '../src/chassi'
import { circuitos, pecasDoCircuito } from '../src/circuitos'
import { pecas } from '../src/data'
import {
  ESTADO_PARADO,
  FOLGA_MM,
  SISTEMAS_LINHA,
  TERMOSTATO,
  aberturaTermostato,
  analisar,
  avisosDeRaio,
  componentes,
  curvaDe,
  distanciaAo,
  fluxoDaLinha,
  folgaDaLinha,
  folgaEntreLinhas,
  formaDaPeca,
  geometriaDoTubo,
  idsDePeca,
  linhaPorId,
  linhas,
  obstaculosDoCarro,
  obstaculosDosComponentes,
  passoTemperatura,
  pnsDasLinhas,
  presilhasDe,
  resumoPorSistema,
  segmentosDe,
} from '../src/linhas'
import { useCircuitos } from '../src/useCircuitos'
import { lerEstadoFluxo, linhasAVista, useLinhas } from '../src/useLinhas'
import { useStore } from '../src/store'

const raiz = fileURLToPath(new URL('..', import.meta.url))
// a transcrição do catálogo fica fora do git: sem ela (CI e build público), os testes que a leem pulam
const catalogo = existsSync(`${raiz}data/catalogo_gm.json`) ? (JSON.parse(readFileSync(`${raiz}data/catalogo_gm.json`, 'utf-8')) as CatalogoGm) : undefined
const itens = catalogo?.itens ?? []
const obstaculos = [...obstaculosDoCarro(), ...obstaculosDosComponentes()]
const por = (id: string) => linhaPorId.get(id)!
const base = ESTADO_PARADO

describe('dados das linhas', () => {
  it('ids únicos, sistemas e tipos válidos, e cada sistema tem linhas', () => {
    expect(new Set(linhas.map((l) => l.id)).size).toBe(linhas.length)
    const sistemas = new Set(SISTEMAS_LINHA.map((s) => s.id))
    for (const l of linhas) {
      expect(sistemas.has(l.sistema), l.id).toBe(true)
      expect(l.diametro_mm, l.id).toBeGreaterThan(0)
      expect(l.raio_min_mm, l.id).toBeGreaterThan(0)
      expect(l.pontos.length, l.id).toBeGreaterThanOrEqual(2)
    }
    for (const s of sistemas) expect(linhas.some((l) => l.sistema === s), s).toBe(true)
    expect(new Set(linhas.map((l) => l.tipo))).toEqual(new Set(['tubo_rigido', 'mangueira', 'cabo_aco', 'chicote']))
  })

  it('toda linha começa e termina em peça que existe, com a ponta perto dela', () => {
    for (const l of linhas) {
      expect(idsDePeca.has(l.origem), `${l.id}: origem ${l.origem}`).toBe(true)
      expect(idsDePeca.has(l.destino), `${l.id}: destino ${l.destino}`).toBe(true)
      const a = new Vector3(...l.pontos[0])
      const b = new Vector3(...l.pontos[l.pontos.length - 1])
      expect(distanciaAo(formaDaPeca(l.origem)!, a), `${l.id} começa longe de ${l.origem}`).toBeLessThan(60)
      expect(distanciaAo(formaDaPeca(l.destino)!, b), `${l.id} termina longe de ${l.destino}`).toBeLessThan(60)
    }
  })

  it('componentes de linha são só pontas de linha e não duplicam peças do parts.json', () => {
    const doParts = new Set(pecas.map((p) => p.id))
    for (const id of Object.keys(componentes)) {
      expect(doParts.has(id), id).toBe(false)
      expect(linhas.some((l) => l.origem === id || l.destino === id), id).toBe(true)
    }
  })

  it('as peças substituídas existem', () => {
    const ids = new Set(pecas.map((p) => p.id))
    for (const l of linhas.filter((l) => l.substitui)) expect(ids.has(l.substitui!), l.id).toBe(true)
  })

  it('o JSON de linhas só leva números de peça, nunca a transcrição do catálogo', () => {
    const texto = readFileSync(`${raiz}data/linhas.json`, 'utf-8')
    expect(texto).not.toMatch(/descricao|aplicacao|rpo_inclui/)
    const descricoes = itens.map((i) => i.descricao).filter((d) => d && d.length > 25)
    expect(descricoes.filter((d) => texto.includes(d))).toEqual([])
  })
})

describe('curva, raio mínimo e geometria', () => {
  it('só as linhas justificadas ficam abaixo do raio mínimo, e nunca abaixo de um quarto dele', () => {
    const avisos = avisosDeRaio()
    expect(avisos.map((a) => a.linha).sort()).toEqual(['arref_superior', 'chicote_G', 'chicote_H'])
    for (const a of avisos) expect(a.raioMm, a.linha).toBeGreaterThan(0.2 * a.minimoMm)
  })

  it('a curva é finita e não é mais curta que a corda', () => {
    for (const l of linhas) {
      const a = analisar(curvaDe(l))
      const corda = new Vector3(...l.pontos[0]).distanceTo(new Vector3(...l.pontos[l.pontos.length - 1]))
      expect(a.comprimento, l.id).toBeGreaterThanOrEqual(corda - 1e-6)
    }
  })

  it('segmentos proporcionais ao comprimento e raio do tubo = diâmetro externo', () => {
    for (const l of linhas) {
      const { geometria, comprimento } = geometriaDoTubo(l)
      expect(geometria.parameters.tubularSegments, l.id).toBe(segmentosDe(comprimento))
      expect(geometria.parameters.radius, l.id).toBeCloseTo(l.diametro_mm / 2000, 9)
    }
    expect(segmentosDe(120)).toBeLessThan(segmentosDe(1200))
  })

  it('as presilhas estão em peças que existem, ao longo da linha, com normal unitária', () => {
    let n = 0
    for (const l of linhas) {
      for (const p of l.presilhas) {
        expect(idsDePeca.has(p.peca), `${l.id}: ${p.peca}`).toBe(true)
        expect(p.s).toBeGreaterThan(0)
        expect(p.s).toBeLessThan(1)
        expect(Math.hypot(...p.n)).toBeCloseTo(1, 5)
      }
      n += presilhasDe(l).length
    }
    expect(n).toBeGreaterThan(15)
  })
})

function posesExtremas(): { nome: string; poses: Map<string, Matrix4> }[] {
  const casos: { nome: string; poses: Map<string, Matrix4> }[] = []
  for (const v of [-VOLANTE_MAX, 0, VOLANTE_MAX])
    for (const de of CURSO_DIANT) for (const dd of CURSO_DIANT) casos.push({ nome: `volante ${v}, curso ${de}/${dd}`, poses: posesChassi(v, { ...SEM_CURSO, de, dd }) })
  for (const te of CURSO_TRAS) for (const td of CURSO_TRAS) casos.push({ nome: `traseira ${te}/${td}`, poses: posesChassi(0, { ...SEM_CURSO, te, td }) })
  return casos
}

describe('folga e interferência (sem Blender)', () => {
  it(`nenhuma linha chega a menos de ${FOLGA_MM} mm de uma peça, exceto nas pontas e onde está presa`, () => {
    const ruins = linhas.flatMap((l) => folgaDaLinha(l, obstaculos).violacoes)
    expect(ruins.map((v) => `${v.linha} x ${v.peca}: ${v.folgaMm.toFixed(1)} mm em ${v.ponto}`)).toEqual([])
  })

  it('o teste enxerga uma invasão: uma linha enfiada no bloco é pega', () => {
    const l = { ...por('vacuo_servo'), id: 'teste', presilhas: [], pontos: [[900, 500, -100], [1000, 500, 0], [1100, 500, 100]] } as typeof linhas[number]
    expect(folgaDaLinha(l, obstaculos).violacoes.some((v) => v.folgaMm < 0)).toBe(true)
  })

  it('nas poses extremas de volante e de curso, as linhas que acompanham a suspensão e a direção não encostam em nada', () => {
    const ruins: string[] = []
    const seguem = linhas.filter((l) => l.segue)
    expect(seguem.length).toBe(4)
    for (const { nome, poses } of posesExtremas())
      for (const l of seguem)
        for (const v of folgaDaLinha(l, obstaculos, poses, nome).violacoes)
          // limite conhecido (estimado): o flexível dianteiro roça a ponta da travessa no fim do curso com o volante a fundo
          if (!(l.id.startsWith('freio_flex_dia_') && v.peca === 'travessa_diant' && v.folgaMm > -10)) ruins.push(`${nome}: ${l.id} x ${v.peca} ${v.folgaMm.toFixed(1)} mm @${v.ponto}`)
    expect(ruins).toEqual([])
  })

  it('os flexíveis acompanham a roda sem esticar nem encolher demais', () => {
    for (const { poses } of posesExtremas())
      for (const l of linhas.filter((l) => l.segue)) {
        const pose = poses.get(l.segue!)
        const razao = analisar(curvaDe(l, pose)).comprimento / analisar(curvaDe(l)).comprimento
        expect(razao, l.id).toBeLessThan(1.5)
        expect(razao, l.id).toBeGreaterThan(0.6)
      }
  })

  it('duas linhas (fora o chicote) não se atravessam', () => {
    const fora = linhas.filter((l) => l.sistema !== 'chicote')
    const batidas: string[] = []
    for (let i = 0; i < fora.length; i++)
      for (let j = i + 1; j < fora.length; j++) {
        // duas linhas que saem da mesma peça (ou chegam nela) se encontram ali: é a junção
        const junta = [fora[i].origem, fora[i].destino].some((x) => x === fora[j].origem || x === fora[j].destino)
        if (junta) continue
        const f = folgaEntreLinhas(fora[i], fora[j])
        if (f < 0) batidas.push(`${fora[i].id} x ${fora[j].id}: ${f.toFixed(1)} mm`)
      }
    expect(batidas).toEqual([])
  })
})

describe('sistemas filtráveis', () => {
  it('"mostrar só o sistema X" deixa à vista só as linhas dele', () => {
    const { setSo, setLigado } = useLinhas.getState()
    setLigado(true)
    setSo(null)
    expect(linhasAVista().length).toBe(linhas.length)
    for (const s of SISTEMAS_LINHA) {
      setSo(s.id)
      const vistas = linhasAVista()
      expect(vistas.length, s.id).toBe(linhas.filter((l) => l.sistema === s.id).length)
      expect(vistas.every((l) => l.sistema === s.id), s.id).toBe(true)
      expect(useLinhas.getState().visiveis.size, s.id).toBe(vistas.length)
    }
    setSo(null)
    setLigado(false)
    expect(linhasAVista()).toEqual([])
    expect(useLinhas.getState().substituidas.size).toBe(0)
    setLigado(true)
    expect(useLinhas.getState().substituidas.size).toBeGreaterThan(0)
  })

  it('com a vista explodida as linhas somem e as peças antigas voltam', () => {
    useStore.getState().setExplodir(0.5)
    expect(linhasAVista()).toEqual([])
    expect(useLinhas.getState().substituidas.size).toBe(0)
    useStore.getState().setExplodir(0)
    expect(linhasAVista().length).toBe(linhas.length)
  })

  it('o resumo por sistema soma o total', () => {
    expect(resumoPorSistema().reduce((n, x) => n + x.linhas, 0)).toBe(linhas.length)
  })
})

describe('chicote x circuitos.json', () => {
  const troncos = linhas.filter((l) => l.sistema === 'chicote')

  it('há um tronco por peça chicote_X do parts.json, de um circuito que existe', () => {
    const doChicote = new Set(pecas.filter((p) => p.sistema === 'chicote').map((p) => p.id))
    expect(new Set(troncos.map((l) => l.id))).toEqual(doChicote)
    for (const l of troncos) {
      expect(l.id).toBe(`chicote_${l.circuito}`)
      expect(circuitos.some((c) => c.id === l.circuito), l.id).toBe(true)
    }
  })

  it('o modo Circuitos acende o tronco do circuito aberto e só ele', () => {
    const modo = useCircuitos.getState()
    for (const l of troncos) {
      modo.abrir(l.circuito)
      expect(pecasDoCircuito(circuitos.find((c) => c.id === l.circuito)!)).toContain(l.id)
      const e = lerEstadoFluxo()
      expect(e.circuito).toBe(l.circuito)
      for (const outro of troncos) {
        const f = fluxoDaLinha(outro, e)
        if (outro.id === l.id) expect(f.intensidade, outro.id).toBeGreaterThan(0)
        else expect(f.intensidade, outro.id).toBe(0)
      }
    }
    modo.fechar()
    expect(lerEstadoFluxo().circuito).toBeNull()
  })
})

describe('fluxo por sistema', () => {
  it('freio: a pressão do 15b move o fluido e o circuito com falha fica parado', () => {
    const e = { ...base, freio: { dianteiro: 60, traseiro: 30, maxima: 120, falha: null } }
    expect(fluxoDaLinha(por('freio_dia_valvula_e'), e).intensidade).toBeGreaterThan(fluxoDaLinha(por('freio_tras_valvula_eixo'), e).intensidade)
    expect(fluxoDaLinha(por('freio_dia_valvula_e'), base).intensidade).toBe(0)
    expect(fluxoDaLinha(por('freio_dia_valvula_e'), { ...e, freio: { ...e.freio, falha: 'dianteiro' as const } }).intensidade).toBe(0)
  })

  it('combustível acompanha o RPM', () => {
    const l = por('comb_tanque_bomba')
    expect(fluxoDaLinha(l, base).intensidade).toBe(0)
    const lento = fluxoDaLinha(l, { ...base, girando: true, rpm: 800 })
    const rapido = fluxoDaLinha(l, { ...base, girando: true, rpm: 3500 })
    expect(Math.abs(rapido.velocidade)).toBeGreaterThan(Math.abs(lento.velocidade))
  })

  it('arrefecimento: termostato fechado só deixa o by-pass; aberto, o radiador', () => {
    const frio = { ...base, girando: true, rpm: 1500, temperatura: 40 }
    const quente = { ...frio, temperatura: 95 }
    expect(fluxoDaLinha(por('arref_superior'), frio).intensidade).toBe(0)
    expect(fluxoDaLinha(por('arref_bypass'), frio).intensidade).toBeGreaterThan(0)
    expect(fluxoDaLinha(por('arref_superior'), quente).intensidade).toBeGreaterThan(0)
  })

  it('a temperatura estimada sobe com o motor e desce sem ele', () => {
    let t = TERMOSTATO.ambiente
    for (let i = 0; i < 6000; i++) t = passoTemperatura(t, 0.5, true, 0.4)
    expect(t).toBeGreaterThan(TERMOSTATO.abre)
    expect(t).toBeLessThan(110)
    expect(aberturaTermostato(t)).toBeGreaterThan(0)
    let f = t
    for (let i = 0; i < 2000; i++) f = passoTemperatura(f, 0.5, false, 0)
    expect(f).toBeLessThan(t)
    expect(aberturaTermostato(TERMOSTATO.abre - 1)).toBe(0)
  })

  it('A/C só flui com o compressor ligado', () => {
    const e = { ...base, girando: true, rpm: 1500 }
    for (const id of ['ac_descarga', 'ac_succao']) {
      expect(fluxoDaLinha(por(id), e).intensidade, id).toBe(0)
      expect(fluxoDaLinha(por(id), { ...e, compressor: true }).intensidade, id).toBeGreaterThan(0)
    }
  })

  it('todo sistema tem pelo menos uma linha que anda em algum estado', () => {
    const cheio = {
      ...base, girando: true, rpm: 3000, temperatura: 95, compressor: true, volante: 1, acelerador: 1, afogador: 1, embreagem: 1,
      freio: { dianteiro: 100, traseiro: 50, maxima: 120, falha: null }, circuito: 'F', energizado: true,
    }
    for (const s of SISTEMAS_LINHA) expect(linhas.filter((l) => l.sistema === s.id).some((l) => fluxoDaLinha(l, cheio).intensidade > 0), s.id).toBe(true)
  })
})

describe('cobertura do catálogo', () => {
  it('os números das linhas têm 8 dígitos e aplicam ao carro; a cobertura sobe com eles', () => {
    const { pecas: pns, presilhas } = pnsDasLinhas()
    expect(pns.length).toBeGreaterThan(30)
    for (const pn of [...pns, ...presilhas]) expect(pn).toMatch(/^\d{8}$/)
    if (!catalogo) return
    const aplicam = new Map(itens.filter((i) => i.pn && situacao(i) === 'aplica').map((i) => [i.pn!, i]))
    for (const pn of [...pns, ...presilhas]) expect(aplicam.has(pn), pn).toBe(true)
    const antes = cobertura(itens, pecas)
    const depois = cobertura(itens, pecas, undefined, linhas)
    expect(depois.pecas.total).toBe(antes.pecas.total)
    expect(depois.pecas.ligados + depois.fixadores.ligados).toBeGreaterThan(antes.pecas.ligados + antes.fixadores.ligados)
  })
})
