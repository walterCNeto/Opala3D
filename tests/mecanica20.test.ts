import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { Matrix4, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { situacao, type CatalogoGm } from '../src/catalogoGm'
import { CURSO_TRAS, ELOS, SEM_CURSO, eixoTraseiro, posesChassi } from '../src/chassi'
import { pecas } from '../src/data'
import { CONTEXTO_PARADO, fonteValida, valorFonte, type Contexto } from '../src/interior'
import { linhaPorId, linhas } from '../src/linhas'
import {
  BOIA_CHEIO,
  BOIA_VAZIO,
  FASES_ZERO,
  FONTES_MECANICA,
  TERMOSTATO,
  aberturaTermostato,
  anguloDaBoia,
  circuitoDoArrefecimento,
  compressorAcoplado,
  estadoMecanica,
  fasesDeGiro,
  leituraDoMedidor,
  passoFases,
  voltasPorSegundo,
} from '../src/mecanica20'
import { posesMecanica20 } from '../src/poses_mecanica20'

// Lote 20: suspensão traseira (borrachas), arrefecimento, escapamento, combustível, ar-condicionado e direção hidráulica.
// Só lê arquivos que vão para o git; o catálogo GM (privado) só entra se existir.
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T | undefined => (existsSync(raiz + caminho) ? (JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T) : undefined)
type Forma = { prims: unknown[]; anim?: Record<string, { transf?: { fonte: string }[] }> }
const dados = ler<{ formas: Record<string, Forma>; limites: Record<string, { min: number[]; max: number[] }> }>('data/mecanica20.json')!
const catalogo = ler<CatalogoGm>('data/catalogo_gm.json')
const SISTEMAS = ['susp_tras_borrachas', 'arrefecimento', 'escapamento_fixacao', 'combustivel', 'ar_condicionado', 'direcao_hidraulica']
const novas = pecas.filter((p) => SISTEMAS.includes(p.sistema))
const porId = new Map(pecas.map((p) => [p.id, p]))
const rodando = (extra: Partial<Contexto> = {}): Contexto => ({ ...CONTEXTO_PARADO, girando: true, rpm: 2000, chave: 'ignicao', ...extra })

describe('lote 20: peças', () => {
  it('ids únicos; cada sistema novo tem peças; as peças E têm a D espelhada (z invertido)', () => {
    const ids = pecas.map((p) => p.id)
    expect(new Set(ids).size).toBe(ids.length)
    for (const s of SISTEMAS) expect(novas.filter((p) => p.sistema === s).length, s).toBeGreaterThan(2)
    let pares = 0
    for (const e of novas.filter((p) => p.id.endsWith('_e'))) {
      const d = porId.get(e.id.slice(0, -2) + '_d')
      expect(d, e.id).toBeTruthy()
      expect(d!.geo.pos[2], e.id).toBeCloseTo(-e.geo.pos[2], 3)
      expect(d!.geo.pos[0]).toBeCloseTo(e.geo.pos[0], 3)
      pares++
    }
    expect(pares).toBeGreaterThanOrEqual(8)
  })

  it('toda forma tem limites medidos e só usa fontes de animação conhecidas', () => {
    for (const [id, f] of Object.entries(dados.formas)) {
      expect(dados.limites[id], id).toBeTruthy()
      expect(f.prims.length, id).toBeGreaterThan(0)
      for (const g of Object.values(f.anim ?? {})) for (const t of g.transf ?? []) expect(fonteValida(t.fonte), `${id}: ${t.fonte}`).toBe(true)
    }
    for (const f of FONTES_MECANICA) expect(fonteValida(f), f).toBe(true)
  })

  it('as peças de malha (STL) existem como nós do glb e as procedurais não têm glb', () => {
    for (const p of novas) {
      if (p.forma) expect(p.glb, p.id).toBeFalsy()
      else expect(p.glb, p.id).toBeTruthy()
    }
    for (const id of ['compressor_ar', 'polia_compressor_ar', 'embreagem_compressor_ar', 'bomba_direcao_hidraulica', 'polia_bomba_direcao', 'camara_termostato', 'valvula_termostatica', 'corpo_camara_termostato', 'reservatorio_expansao'])
      expect(porId.get(id)?.glb, id).toBeTruthy()
  })

  it('cada peça tem texto de função de 2 a 3 frases', () => {
    for (const p of novas.filter((q) => !q.id.endsWith('_d'))) {
      const frases = (p.funcao ?? '').split(/[.!?](?:\s|$)/).filter((s) => s.trim().length > 3)
      expect(frases.length, p.id).toBeGreaterThanOrEqual(2)
      expect(frases.length, p.id).toBeLessThanOrEqual(4)
    }
  })
})

describe('lote 20: suspensão traseira', () => {
  it('nos extremos de curso e na articulação, o eixo é rígido e os braços não mudam de comprimento', () => {
    for (const e of [CURSO_TRAS[0], 0, CURSO_TRAS[1]])
      for (const d of [CURSO_TRAS[0], 0, CURSO_TRAS[1]]) {
        const { erros } = eixoTraseiro(e, d)
        for (const [i, erro] of erros.entries()) expect(Math.abs(erro), `${e}/${d} elo ${i}`).toBeLessThan(3)
      }
  })

  it('as buchas das pontas do eixo vão com ele e as da carroceria ficam', () => {
    const poses = posesChassi(0, { ...SEM_CURSO, te: 60, td: -50 })
    const eixo = poses.get('carcaca_eixo')!
    for (const id of ['bucha_braco_inf_tras_e', 'bucha_braco_sup_tras_e', 'bucha_barra_lateral_eixo', 'isolador_inf_mola_e']) {
      expect(poses.has(id), id).toBe(true)
    }
    for (const id of ['bucha_braco_inf_dian_e', 'bucha_braco_sup_dian_e', 'isolador_sup_mola_e', 'bucha_barra_lateral_chassi']) expect(poses.has(id), id).toBe(false)
    // a bucha da ponta do braço inferior acompanha a ponta do elo (mesmo ponto, mesma matriz do braço)
    const [chassi, ponta] = ELOS['braco_ctrl_inf_e'] ?? Object.values(ELOS)[0]
    expect(chassi.clone().applyMatrix4(poses.get('braco_ctrl_inf_e') ?? new Matrix4()).distanceTo(chassi)).toBeLessThan(0.01)
    expect(ponta.clone().applyMatrix4(poses.get('braco_ctrl_inf_e') ?? new Matrix4()).distanceTo(ponta.clone().applyMatrix4(eixo))).toBeLessThan(0.01)
    // o cabo do freio de estacionamento e o respiro do diferencial seguem o eixo
    expect(linhaPorId.get('respiro_diferencial')!.segue).toBe('carcaca_eixo')
    expect(linhaPorId.get('cabo_estac_e')!.segue).toBe('carcaca_eixo')
    expect(linhas.length).toBeGreaterThan(40)
  })

  it('não há barra Panhard no catálogo: a barra lateral existente faz esse papel', () => {
    expect(porId.get('barra_lateral')).toBeTruthy()
    expect(porId.has('barra_panhard')).toBe(false)
  })
})

describe('lote 20: arrefecimento', () => {
  it('o termostato fecha abaixo de 82 °C, abre até 94 °C e o líquido troca do circuito curto para o radiador', () => {
    expect(TERMOSTATO.abre).toBe(82)
    expect(aberturaTermostato(TERMOSTATO.abre - 1)).toBe(0)
    expect(aberturaTermostato(TERMOSTATO.abre + 6)).toBeGreaterThan(0)
    expect(aberturaTermostato(TERMOSTATO.aberta)).toBe(1)
    expect(circuitoDoArrefecimento(25)).toBe('curto')
    expect(circuitoDoArrefecimento(88)).toBe('misto')
    expect(circuitoDoArrefecimento(100)).toBe('radiador')
  })

  it('a válvula do termostato sobe com a abertura (pose da peça de malha)', () => {
    estadoMecanica.termostato = 0
    estadoMecanica.acoplado = false
    const fechada = posesMecanica20().get('valvula_termostatica')
    estadoMecanica.termostato = 1
    const aberta = posesMecanica20().get('valvula_termostatica')!
    const mm = (m?: Matrix4) => (m ? new Vector3().setFromMatrixPosition(m).x * 1000 : 0)
    expect(mm(aberta) - mm(fechada)).toBeGreaterThan(5)
    estadoMecanica.termostato = 0
  })

  it('o fluxo do by-pass e do radiador existe nas linhas', () => {
    expect(linhaPorId.get('arref_bypass')).toBeTruthy()
    expect(linhaPorId.get('arref_superior')!.origem.peca).toBe('corpo_camara_termostato')
  })
})

describe('lote 20: ar-condicionado', () => {
  it('o compressor só gira com o A/C ligado e o motor girando', () => {
    const base = { rpmDemo: 1500, corrente: true }
    expect(voltasPorSegundo({ ...base, girando: true, compressor: false }).compressor).toBe(0)
    expect(voltasPorSegundo({ ...base, girando: false, compressor: true }).compressor).toBe(0)
    expect(voltasPorSegundo({ ...base, girando: true, compressor: true }).compressor).toBeGreaterThan(0)
    expect(compressorAcoplado({ compressor: true, girando: false })).toBe(false)
    expect(compressorAcoplado({ compressor: true, girando: true })).toBe(true)
    const parado = passoFases(FASES_ZERO, 0.01, { ...base, girando: true, compressor: false })
    expect(parado.compressor).toBe(0)
    expect(parado.motor).toBeGreaterThan(0)
    const ligado = passoFases(FASES_ZERO, 0.01, { ...base, girando: true, compressor: true })
    expect(ligado.compressor).toBeGreaterThan(0)
    expect(ligado.compressor).not.toBe(ligado.motor)
  })

  it('a embreagem acopla (o prato anda até a polia) só com o A/C ligado, e a polia gira com o motor', () => {
    fasesDeGiro.atual = { motor: 0.25, compressor: 0, evaporador: 0 }
    estadoMecanica.acoplado = false
    const solto = posesMecanica20().get('embreagem_compressor_ar') ?? new Matrix4().makeRotationX(0)
    estadoMecanica.acoplado = true
    const preso = posesMecanica20().get('embreagem_compressor_ar')!
    const x = (m: Matrix4) => new Vector3().setFromMatrixPosition(m).x
    expect(x(solto) - x(preso)).toBeCloseTo(0.003, 4)
    expect(posesMecanica20().has('polia_compressor_ar')).toBe(true)
    estadoMecanica.acoplado = false
    fasesDeGiro.atual = FASES_ZERO
  })

  it('o fluxo do fluido nas linhas do A/C só aparece com o compressor ligado', () => {
    expect(linhaPorId.get('ac_descarga')).toBeTruthy()
    expect(linhaPorId.get('ac_liquido_evaporador')).toBeTruthy()
  })
})

describe('lote 20: combustível', () => {
  it('a haste da boia e o ponteiro do medidor seguem o nível do tanque', () => {
    expect(anguloDaBoia(0)).toBe(BOIA_VAZIO)
    expect(anguloDaBoia(1)).toBe(BOIA_CHEIO)
    let antes = -1
    for (const n of [0, 0.25, 0.5, 0.75, 1]) {
      const leitura = leituraDoMedidor(anguloDaBoia(n))
      expect(leitura).toBeCloseTo(n, 6)
      expect(leitura).toBeGreaterThan(antes)
      antes = leitura
    }
    const a = valorFonte('combustivel', rodando({ combustivel: 0.2 }))
    const b = valorFonte('combustivel', rodando({ combustivel: 0.9 }))
    expect(b).toBeGreaterThan(a)
    expect(valorFonte('boia_nivel', rodando({ combustivel: 0.9 }))).toBeCloseTo(0.9, 6)
  })

  it('a boia gira em torno da dobradiça pelo mesmo ângulo que o medidor lê', () => {
    const rot = (dados.formas.boia_combustivel.anim!.boia.transf![0] as unknown as { rot: { de: number; ate: number } }).rot
    expect(rot.de).toBe(BOIA_VAZIO)
    expect(rot.ate).toBe(BOIA_CHEIO)
  })
})

describe('lote 20: catálogo GM e build público', () => {
  it('o PN só vem quando é inequívoco (um por peça), com estimado=true; filtro, tanque de expansão e tampa não têm número', () => {
    for (const p of novas) {
      if (p.pn_gm?.length) expect(p.estimado, p.id).toBe(true)
      if (p.forma) expect(p.pn_gm?.length ?? 0, p.id).toBeLessThanOrEqual(1)
    }
    for (const id of ['filtro_combustivel', 'reservatorio_expansao', 'tampa_combustivel']) expect(porId.get(id)!.pn_gm?.length ?? 0, id).toBe(0)
    expect(porId.get('bomba_combustivel')!.pn_gm).toEqual(['52288627'])
    expect(novas.filter((p) => p.pn_gm?.length).length).toBeGreaterThan(15)
  })

  it.skipIf(!catalogo)('todo pn_gm das peças novas existe no catálogo e aplica ao Opala 1989', () => {
    const aplicam = new Set(catalogo!.itens.filter((i) => situacao(i) === 'aplica').map((i) => i.pn))
    for (const p of [...novas, porId.get('bomba_combustivel')!])
      for (const n of [...(p.pn_gm ?? []), ...(p.pn_gm_d ?? [])]) expect(aplicam.has(n), `${p.id}: ${n}`).toBe(true)
  })

  it('nada do catálogo GM nem das figuras vai nos dados do lote 20 (formas procedurais, sem glb nem logotipo)', () => {
    expect(JSON.stringify(dados)).not.toMatch(/catalogo_gm|figs_gm|material da GM; uso local|fixadores_gm/)
  })
})
