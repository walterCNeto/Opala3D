import { Matrix4, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import cfg from '../data/transmissao.json'
import { figuras, itemDoCatalogo, pecas, pecasDoItem } from '../src/data'
import {
  CONJUNTOS,
  CONJUNTO_DA_PECA,
  DENTES,
  FASE_ZERO,
  FLEXAO_MAX,
  GANHO_ARO,
  MARCHAS,
  POSICOES_H,
  RELACAO_DIF,
  RELACAO_RE,
  acoplamento,
  angulosCambio,
  cursoRolamento,
  curvaDoVolante,
  deslocamentoHastes,
  embreagemAcionada,
  escalaDiafragma,
  flexao,
  giroSatelites,
  itemDaPeca,
  limitarH,
  marchaDaPosicao,
  passoSaida,
  posesTransmissao,
  recuoDisco,
  recuoPrato,
  relacaoMarcha,
  relacaoPorDentes,
  relacaoTotal,
  rotacaoSaida,
  rotacaoSemiarvores,
  tentarEngatar,
  type Marcha,
} from '../src/transmissao'
import { ehDetalhe } from '../src/etapas'
import { VOLANTE_MAX } from '../src/chassi'

const peca = (id: string) => pecas.find((p) => p.id === id)!

describe('relações de marcha', () => {
  it('as da caixa manual de 4 marchas e a ré, de parts.json', () => {
    expect(MARCHAS.map(relacaoMarcha)).toEqual([3.07, 2.02, 1.39, 1.0, 3.57, null])
    expect(RELACAO_RE).toBe(3.57)
  })

  it('relação total = câmbio × diferencial 2,73', () => {
    expect(RELACAO_DIF).toBe(2.73)
    expect(relacaoTotal('1')).toBeCloseTo(3.07 * 2.73, 10)
    expect(relacaoTotal('4')).toBeCloseTo(2.73, 10)
    expect(relacaoTotal('R')).toBeCloseTo(3.57 * 2.73, 10)
    expect(relacaoTotal('N')).toBeNull()
  })

  it('a contagem de dentes das malhas dá as mesmas relações (até 0,005; a ré até 0,01)', () => {
    for (const m of ['1', '2', '3', '4'] as Marcha[]) expect(Math.abs(relacaoPorDentes(m)! - relacaoMarcha(m)!), m).toBeLessThan(0.005)
    expect(Math.abs(relacaoPorDentes('R')! - 3.57)).toBeLessThan(0.01)
    expect(relacaoPorDentes('N')).toBeNull()
  })

  it('a saída gira entrada / relação, ao contrário na ré, e para em ponto morto', () => {
    expect(rotacaoSaida(3070, '1')).toBeCloseTo(1000, 6)
    expect(rotacaoSaida(1000, '4')).toBeCloseTo(1000, 6)
    expect(rotacaoSaida(3570, 'R')).toBeCloseTo(-1000, 6)
    expect(rotacaoSaida(1000, 'N')).toBe(0)
  })

  it('integrando o giro, o eixo de saída anda na relação dos dentes (e engrenado o par nunca escorrega)', () => {
    for (const m of ['1', '2', '3', '4'] as Marcha[]) {
      let saida = 0
      let antes = angulosCambio(0)
      const passo = 0.01
      let entrada = 0
      for (let i = 0; i < 2000; i++) {
        entrada += passo
        const depois = angulosCambio(entrada)
        saida = passoSaida(saida, m, antes, depois, passo)
        antes = depois
      }
      expect(entrada / saida, m).toBeCloseTo(relacaoPorDentes(m)!, 6)
    }
    // ré: absoluta (a engrenagem da ré desliza nas estrias e engata na posição que o trem pede) e em sentido contrário
    const a = angulosCambio(1)
    expect(passoSaida(0, 'R', angulosCambio(0), a, 1)).toBeCloseTo(a.re, 12)
    // a ré gira ao contrário das marchas à frente e na relação da ré
    expect(a.re).toBeLessThan(0)
    expect(1 / Math.abs(a.re)).toBeCloseTo(relacaoPorDentes('R')!, 9)
  })
})

describe('embreagem e pedal', () => {
  it('pedal solto: acoplada, disco preso; pisado: livre, com o disco de pressão recuado e folga nos dois lados do disco', () => {
    expect(acoplamento(0)).toBe(1)
    expect(embreagemAcionada(0)).toBe(false)
    expect(acoplamento(1)).toBe(0)
    expect(embreagemAcionada(1)).toBe(true)
    expect(flexao(0.1)).toBe(0) // folga livre do pedal
    expect(flexao(1)).toBeCloseTo(FLEXAO_MAX, 6)
    expect(recuoPrato(1)).toBeCloseTo(FLEXAO_MAX * GANHO_ARO, 6)
    expect(recuoPrato(1)).toBeGreaterThan(8)
    expect(recuoDisco(1)).toBeCloseTo(recuoPrato(1) / 2, 6)
    expect(escalaDiafragma(1)).toBeCloseTo(0, 6)
    expect(escalaDiafragma(0)).toBe(1)
    // sobe e desce sem retroceder
    let ant = 1
    for (let p = 0; p <= 1.0001; p += 0.01) {
      expect(acoplamento(p)).toBeLessThanOrEqual(ant + 1e-12)
      ant = acoplamento(p)
    }
  })

  it('o rolamento anda o curso que o garfo dá, e o aro do diafragma recua pelo que as pontas avançam', () => {
    expect(cursoRolamento(0)).toBe(0)
    expect(cursoRolamento(1)).toBeGreaterThan(cfg.embreagem.folga_livre + FLEXAO_MAX - 0.5)
    expect(cursoRolamento(1)).toBeLessThan(10)
    const dedo = cfg.embreagem.desloc_ponta
    const rim = (dedo / (cfg.embreagem.r_fulcro - cfg.embreagem.r_ponta)) * (cfg.embreagem.r_aro - cfg.embreagem.r_fulcro)
    expect(recuoPrato(1)).toBeCloseTo(rim, 6)
  })
})

describe('engate: padrão em H e embreagem', () => {
  it('só engata com a embreagem acionada; ponto morto sempre', () => {
    expect(tentarEngatar('1', 0).ok).toBe(false)
    expect(tentarEngatar('1', 0).aviso).toMatch(/embreagem/i)
    expect(tentarEngatar('R', 0.3).ok).toBe(false)
    expect(tentarEngatar('3', 1).ok).toBe(true)
    expect(tentarEngatar('N', 0).ok).toBe(true)
  })

  it('cada posição do H dá a marcha certa', () => {
    for (const m of MARCHAS) expect(marchaDaPosicao(POSICOES_H[m]), m).toBe(m)
    expect(marchaDaPosicao({ col: 0, lin: 0.5 })).toBe('N')
    expect(marchaDaPosicao({ col: 0.4, lin: 1 })).toBe('N')
    expect(marchaDaPosicao({ col: 2, lin: -1 })).toBe('N')
  })

  it('só se troca de coluna no ponto morto; a ré não tem posição de trás', () => {
    expect(limitarH({ col: 0, lin: 1 }, { col: 1, lin: 1 })).toEqual({ col: 0, lin: 1 })
    expect(limitarH({ col: 0, lin: 0 }, { col: 1, lin: 1 })).toEqual({ col: 1, lin: 0 })
    expect(limitarH({ col: 2, lin: 0.5 }, { col: 2, lin: -1 }).lin).toBe(0)
    expect(limitarH({ col: 1, lin: 0 }, { col: 1, lin: -5 })).toEqual({ col: 1, lin: -1 })
  })

  it('as hastes andam o curso: para a frente do H empurra para trás', () => {
    const c = cfg.cambio.curso_luva
    expect(deslocamentoHastes(POSICOES_H['1'])).toEqual({ h12: -c, h34: 0, hre: 0 })
    expect(deslocamentoHastes(POSICOES_H['2'])).toEqual({ h12: c, h34: 0, hre: 0 })
    expect(deslocamentoHastes(POSICOES_H['3'])).toEqual({ h12: 0, h34: -c, hre: 0 })
    expect(deslocamentoHastes(POSICOES_H['4'])).toEqual({ h12: 0, h34: c, hre: 0 })
    expect(deslocamentoHastes(POSICOES_H.R)).toEqual({ h12: 0, h34: 0, hre: -cfg.cambio.curso_re })
    expect(deslocamentoHastes(POSICOES_H.N)).toEqual({ h12: 0, h34: 0, hre: 0 })
  })
})

describe('diferencial', () => {
  it('em reta as duas semiárvores giram igual, a média é a entrada / 2,73', () => {
    const r = rotacaoSemiarvores(2730, 0)
    expect(r.e).toBeCloseTo(1000, 9)
    expect(r.d).toBeCloseTo(1000, 9)
    expect(r.media).toBeCloseTo(1000, 9)
    expect(curvaDoVolante(0).raio).toBe(Infinity)
    expect(giroSatelites(r.e, r.d)).toBe(0)
  })

  it('em curva a roda de dentro gira menos, a média continua sendo a entrada / 2,73', () => {
    for (const v of [90, 270, VOLANTE_MAX, -90, -270, -VOLANTE_MAX]) {
      const r = rotacaoSemiarvores(2730, v)
      expect((r.e + r.d) / 2, `volante ${v}`).toBeCloseTo(1000, 9)
      expect(r.e).not.toBeCloseTo(r.d, 3)
      // volante positivo = horário = curva à direita: a roda D é a de dentro
      if (v > 0) expect(r.d).toBeLessThan(r.e)
      else expect(r.e).toBeLessThan(r.d)
      expect(giroSatelites(r.e, r.d)).not.toBe(0)
    }
    // raio da curva plausível no batente (um Opala faz cerca de 5 a 6 m)
    const { raio } = curvaDoVolante(VOLANTE_MAX)
    expect(raio / 1000).toBeGreaterThan(4)
    expect(raio / 1000).toBeLessThan(12)
  })

  it('a relação coroa/pinhão dos dentes é a de parts.json (41:15 = 2,73)', () => {
    expect(Math.abs(41 / 15 - RELACAO_DIF)).toBeLessThan(0.005)
  })
})

describe('poses e vista explodida', () => {
  const repouso = { pedal: 0, alavanca: POSICOES_H.N, fase: FASE_ZERO, desmontagem: 0, conjunto: null }
  const ehIdentidade = (m: Matrix4) => m.equals(new Matrix4()) || m.elements.every((v, i) => Math.abs(v - new Matrix4().elements[i]) < 1e-9)

  it('em repouso nenhuma peça sai do lugar', () => {
    const poses = posesTransmissao(repouso)
    for (const [id, m] of poses) expect(ehIdentidade(m), id).toBe(true)
  })

  it('pedal a fundo: o disco de pressão recua, o disco anda metade, o rolamento avança e o diafragma achata', () => {
    const poses = posesTransmissao({ ...repouso, pedal: 1 })
    const x = (id: string) => new Vector3().setFromMatrixPosition(poses.get(id)!).x * 1000
    expect(x('disco_pressao')).toBeCloseTo(-recuoPrato(1), 6)
    expect(x('disco_embreagem')).toBeCloseTo(-recuoDisco(1), 6)
    expect(x('rolamento_encosto')).toBeCloseTo(cursoRolamento(1), 6)
    expect(poses.get('diafragma_embreagem')!.elements[0]).toBeCloseTo(escalaDiafragma(1), 6)
    // o cabo acompanha o pedal e o garfo: deixa de ser a identidade
    expect(ehIdentidade(poses.get('cabo_embreagem')!)).toBe(false)
  })

  it('o aro do diafragma e o aro do disco de pressão ficam em contato em qualquer pedal', () => {
    for (const p of [0, 0.3, 0.6, 1]) {
      const poses = posesTransmissao({ ...repouso, pedal: p })
      const aro = new Vector3(cfg.embreagem.aro_prato_x, 0, 0).multiplyScalar(0.001)
      const prato = aro.clone().applyMatrix4(poses.get('disco_pressao')!)
      const incl = cfg.embreagem.desloc_ponta / (cfg.embreagem.r_fulcro - cfg.embreagem.r_ponta)
      // a chapa do diafragma é escalada em torno do plano do meio dela, no anel de apoio
      const frente = cfg.embreagem.x_fulcro_frente - cfg.embreagem.espessura_diafragma / 2 + incl * (cfg.embreagem.r_aro - cfg.embreagem.r_fulcro)
      const dia = new Vector3(frente, 0, 0).multiplyScalar(0.001).applyMatrix4(poses.get('diafragma_embreagem')!)
      expect(Math.abs(prato.x - dia.x) * 1000, `pedal ${p}`).toBeLessThan(0.01)
    }
  })

  it('a luva do sincronizador e a haste andam juntas com a alavanca; a ré desliza', () => {
    for (const m of ['1', '2', '3', '4', 'R'] as Marcha[]) {
      const poses = posesTransmissao({ ...repouso, pedal: 1, alavanca: POSICOES_H[m] })
      const h = deslocamentoHastes(POSICOES_H[m])
      const x = (id: string) => new Vector3().setFromMatrixPosition(poses.get(id)!).x * 1000
      expect(x('haste_12'), m).toBeCloseTo(h.h12, 6)
      expect(x('sincronizador_12'), m).toBeCloseTo(h.h12, 6)
      expect(x('haste_34'), m).toBeCloseTo(h.h34, 6)
      expect(x('sincronizador_34'), m).toBeCloseTo(h.h34, 6)
      expect(x('haste_re'), m).toBeCloseTo(h.hre, 6)
      expect(x('engrenagem_re'), m).toBeCloseTo(h.hre, 6)
    }
  })

  it('a vista explodida desloca cada peça do conjunto aberto pelo vetor da tabela; o resto fica', () => {
    const poses = posesTransmissao({ ...repouso, desmontagem: 1, conjunto: 'cambio' })
    const t = (id: string) => new Vector3().setFromMatrixPosition(poses.get(id)!).multiplyScalar(1000)
    expect(t('tampa_cambio').z).toBeCloseTo(-230, 6)
    expect(t('eixo_piloto').x).toBeCloseTo(110, 6)
    expect(poses.has('tuchos')).toBe(false)
    const metade = posesTransmissao({ ...repouso, desmontagem: 0.5, conjunto: 'cambio' })
    expect(new Vector3().setFromMatrixPosition(metade.get('tampa_cambio')!).z * 1000).toBeCloseTo(-115, 6)
  })

  it('a ordem das peças ao longo do eixo se mantém na vista explodida da embreagem', () => {
    const d = CONJUNTOS.embreagem.deslocamento
    const ordem = ['volante_motor', 'disco_embreagem', 'disco_pressao', 'diafragma_embreagem', 'embreagem', 'rolamento_encosto']
    for (let i = 1; i < ordem.length; i++) expect(d[ordem[i]][0], ordem[i]).toBeLessThan(d[ordem[i - 1]][0])
    // o câmbio sai para trás de todas, levando o eixo piloto
    expect(d.eixo_piloto[0]).toBeLessThan(d.rolamento_encosto[0] + 110)
  })
})

describe('dados das peças internas', () => {
  const ids = (c: keyof typeof CONJUNTOS) => Object.keys(CONJUNTOS[c].deslocamento)

  it('todo id dos conjuntos existe no parts.json, todo item_ref existe no catálogo, e há rótulo para quase todas', () => {
    for (const c of ['embreagem', 'cambio', 'diferencial'] as const)
      for (const id of ids(c)) {
        const p = peca(id)
        expect(p, id).toBeDefined()
        for (const r of p.itens_ref ?? []) expect(itemDoCatalogo(r, figuras), `${id} ${r}`).toBeDefined()
        if (id !== 'carcaca_eixo') expect(itemDaPeca(p), `rótulo de ${id}`).toBeDefined()
        expect(CONJUNTO_DA_PECA[id]).toBeDefined()
      }
  })

  it('os itens do manual pedidos: embreagem 28/25/34, câmbio 8/19/29/24/15/32/39/13/26, diferencial 29/14/20/24/27/25', () => {
    const tem = (ref: string, id: string) => expect(pecasDoItem(ref.split(':')[0], Number(ref.split(':')[1])), ref).toContain(id)
    tem('339:28', 'disco_pressao')
    tem('339:25', 'disco_embreagem')
    tem('339:34', 'rolamento_encosto')
    tem('339:32', 'garfo_embreagem')
    tem('343:8', 'eixo_piloto')
    tem('343:19', 'eixo_principal')
    tem('343:29', 'engrenagem_1a')
    tem('343:24', 'engrenagem_2a')
    tem('343:15', 'engrenagem_3a')
    tem('343:32', 'engrenagem_re')
    tem('343:39', 'trem_secundario')
    tem('343:13', 'sincronizador_34')
    tem('343:26', 'sincronizador_12')
    tem('344:18', 'haste_12')
    tem('344:14', 'setor_34')
    tem('344:15', 'setor_12')
    tem('345:25', 'haste_12')
    tem('346:29', 'pinhao_diferencial')
    tem('346:14', 'diferencial')
    tem('346:20', 'satelite_dif_a')
    tem('346:24', 'satelite_dif_b')
    tem('346:27', 'planetaria_e')
    tem('346:27', 'planetaria_d')
    tem('346:25', 'eixo_satelites')
    for (const r of ['346:6', '346:12', '346:16']) expect(pecasDoItem('346', Number(r.split(':')[1])).length, r).toBeGreaterThan(0)
  })

  it('as internas ficam no segundo arquivo (detalhe); a carcaça e a tampa do câmbio, no principal ou no detalhe, com glb próprio', () => {
    for (const id of ['disco_pressao', 'trem_secundario', 'sincronizador_12', 'satelite_dif_a', 'planetaria_d', 'rolamento_dif_d'])
      expect(ehDetalhe(peca(id)), id).toBe(true)
    expect(peca('garfo_embreagem').geo.pos[0]).toBe(cfg.embreagem.garfo.x)
  })

  it('a relação de dentes de transmissao.json confere (entrada 28/20, ré 50/10 com intermediária de 16)', () => {
    expect(DENTES.piloto).toBe(28)
    expect(DENTES.secEntrada).toBe(20)
    expect([DENTES.re, DENTES.secRe, DENTES.intermediaria]).toEqual([50, 10, 16])
  })
})
