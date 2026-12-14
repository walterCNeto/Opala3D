import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { Vector3 } from 'three'
import { configuracao, situacao, type CatalogoGm } from '../src/catalogoGm'
import { pecas } from '../src/data'
import { FUNDO } from '../src/interior'
import { matrizDoGrupo } from '../src/interior_transf'
import { linhaPorId } from '../src/linhas'

// Lote 22b: o modelo converge para o carro real (fotos do cofre, do vídeo do painel e do exterior em refs/fotos, fora do git).
const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T => JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T
type Caixa = { min: number[]; max: number[] }
type Prim = { p: string; g?: string; a?: number[]; b?: number[]; c?: number[]; d?: number[]; texto?: string; r?: number }
type Forma = { prims: Prim[]; anim?: Record<string, { transf: { fonte: string; rot: { c: number[]; eixo: number[]; de: number; ate: number } }[] }> }
const mec = ler<{ formas: Record<string, Forma>; limites: Record<string, Caixa> }>('data/mecanica20.json')
const interior = ler<{ formas: Record<string, Forma>; limites: Record<string, Caixa> }>('data/interior.json')
const porId = new Map(pecas.map((p) => [p.id, p]))

/** caixa da peça no carro: a geo, deslocada e dimensionada pelo envelope da malha quando ele existe */
const caixaGeo = (id: string): Caixa => {
  const g = porId.get(id)!.geo as { pos: number[]; dim: number[]; envelope?: { dim: number[]; centro: number[] } }
  const c = g.envelope ? g.pos.map((v, i) => v + g.envelope!.centro[i]) : g.pos
  const d = g.envelope ? g.envelope.dim : g.dim
  return { min: c.map((v, i) => v - d[i] / 2), max: c.map((v, i) => v + d[i] / 2) }
}
const centro = (b: Caixa) => b.min.map((v, i) => (v + b.max[i]) / 2)
const dim = (b: Caixa) => b.max.map((v, i) => v - b.min[i])

describe('cofre: compressor do A/C na cota do cabeçote, alternador mais baixo', () => {
  const comp = caixaGeo('compressor_ar')
  const alt = caixaGeo('alternador')
  const cab = caixaGeo('cabecote')
  const tampa = caixaGeo('tampa_valvulas')

  it('o compressor fica acima do alternador e na altura do cabeçote (±60 mm), do lado do passageiro, na frente do cabeçote', () => {
    expect(comp.min[1]).toBeGreaterThan(alt.max[1]) // acima do alternador (todo o corpo)
    expect(Math.abs(centro(comp)[1] - centro(cab)[1])).toBeLessThanOrEqual(60)
    expect(centro(comp)[1]).toBeGreaterThan(cab.min[1]) // e dentro da faixa do cabeçote até a tampa de válvulas
    expect(centro(comp)[1]).toBeLessThan(tampa.max[1])
    expect(centro(comp)[2]).toBeGreaterThan(0) // +z = passageiro
    expect(alt.max[2]).toBeLessThan(0) // o alternador fica do lado do motorista
    expect(comp.min[0]).toBeGreaterThanOrEqual(cab.max[0] - 1) // na frente do cabeçote, não dentro dele
  })

  it('o alternador desceu (y 500 -> 450) e ficou abaixo do cabeçote', () => {
    expect((porId.get('alternador')!.geo as { pos: number[] }).pos[1]).toBeLessThanOrEqual(455)
    expect(alt.max[1]).toBeLessThan(cab.min[1])
    // as peças do alternador (carcaça, rotor, polia...) andaram juntas
    for (const id of ['alt_carcaca_tras', 'alt_rotor', 'alt_polia', 'alt_estator', 'alt_ventilador'])
      expect((porId.get(id)!.geo as { pos: number[] }).pos).toEqual((porId.get('alternador')!.geo as { pos: number[] }).pos)
  })

  it('preso pelo suporte à frente do cabeçote e alinhado à correia (plano x 1574)', () => {
    const sup = mec.limites.suporte_compressor_ar
    expect(Math.abs(sup.min[0] - cab.max[0])).toBeLessThan(15) // a chapa encosta na frente do cabeçote
    expect(sup.min[1]).toBeGreaterThan(cab.min[1] - 40)
    const polia = caixaGeo('polia_compressor_ar')
    const correia = mec.limites.correia_compressor_ar
    expect(Math.abs(centro(polia)[0] - (correia.min[0] + correia.max[0]) / 2)).toBeLessThan(6)
    expect(correia.max[1]).toBeGreaterThan(centro(polia)[1]) // a correia sobe da manivela até a polia do compressor
  })

  it('o reservatório de expansão e a carcaça do termostato: termostato na frente do cabeçote, mangueira superior ao radiador, reservatório do lado do motorista', () => {
    const cam = caixaGeo('camara_termostato')
    expect(Math.abs(cam.min[0] - cab.max[0])).toBeLessThan(5) // na frente do cabeçote
    expect(centro(cam)[1]).toBeGreaterThan(cab.min[1])
    const sup = linhaPorId.get('arref_superior')!
    expect(sup.origem).toBe('corpo_camara_termostato')
    expect(sup.destino).toBe('radiador')
    const rad = caixaGeo('radiador')
    const fim = sup.pontos[sup.pontos.length - 1]
    expect(fim[0]).toBeGreaterThan(rad.min[0] - 5) // a mangueira termina no radiador
    expect(centro(caixaGeo('reservatorio_expansao'))[2]).toBeLessThan(-300) // ao lado do radiador, no lado do motorista (foto)
    expect(linhaPorId.get('arref_reservatorio')!.destino).toBe('reservatorio_expansao')
  })
})

describe('cofre: acumulador de pé entre o compressor e a bateria', () => {
  const ac = mec.limites.acumulador_ac
  const comp = caixaGeo('compressor_ar')
  const bat = caixaGeo('bateria')

  it('entre o compressor e a bateria (x e z), na altura do compressor, de pé', () => {
    const c = centro(ac)
    const cc = centro(comp)
    const cb = centro(bat)
    expect(c[0]).toBeGreaterThan(Math.min(cc[0], cb[0]))
    expect(c[0]).toBeLessThan(Math.max(cc[0], cb[0]))
    expect(c[2]).toBeGreaterThan(Math.min(cc[2], cb[2]))
    expect(c[2]).toBeLessThan(Math.max(cc[2], cb[2]))
    expect(Math.abs(c[1] - cc[1])).toBeLessThanOrEqual(80)
    const d = dim(ac)
    expect(d[1]).toBeGreaterThan(d[0]) // de pé: mais alto que largo e que fundo
    expect(d[1]).toBeGreaterThan(d[2])
    // a menos de 200 mm do compressor, mais perto dele do que da bateria
    expect(Math.hypot(c[0] - cc[0], c[1] - cc[1], c[2] - cc[2])).toBeLessThan(200)
    expect(Math.hypot(c[0] - cc[0], c[2] - cc[2])).toBeLessThan(Math.hypot(c[0] - cb[0], c[2] - cb[2]))
  })

  it('não toca o compressor, o radiador nem a bateria (folga >= 10 mm por caixa)', () => {
    const folga = (a: Caixa, b: Caixa) => Math.max(...[0, 1, 2].map((i) => Math.max(a.min[i] - b.max[i], b.min[i] - a.max[i])))
    for (const alvo of [comp, caixaGeo('radiador'), bat, mec.limites.defletor_radiador]) expect(folga(ac, alvo)).toBeGreaterThanOrEqual(10)
  })
})

describe('tanque na traseira, com o bocal atrás da placa basculante', () => {
  const tanque = caixaGeo('tanque')
  const eixo = caixaGeo('carcaca_eixo')
  const piso = caixaGeo('assoalho_tras')
  const gargalo = mec.limites.gargalo_combustivel
  const placa = mec.limites.placa_traseira_basculante
  const tampa = mec.limites.tampa_combustivel
  const CORPO_PLACA = 4 // espessura da chapa da placa (x)

  it('sob o assoalho do porta-malas, atrás do eixo traseiro, entre as caixas de roda', () => {
    expect(tanque.max[0]).toBeLessThan(eixo.min[0]) // todo atrás do eixo (x menor)
    expect(tanque.min[1]).toBeLessThan(piso.min[1] + 30) // pendurado sob o piso
    expect(centro(tanque)[1]).toBeLessThan(piso.max[1])
    expect(centro(tanque)[0]).toBeGreaterThan(piso.min[0]) // sob o piso do porta-malas
    expect(centro(tanque)[0]).toBeLessThan(piso.max[0])
    expect(tanque.min[2]).toBeGreaterThan(caixaGeo('caixa_roda_tras_e').max[2]) // entre as caixas de roda (E e D)
    expect(tanque.max[2]).toBeLessThan(caixaGeo('caixa_roda_tras_d').min[2])
  })

  it('o gargalo termina atrás da placa traseira: logo à frente da face de dentro dela, no centro', () => {
    const faceDeDentro = placa.min[0] + CORPO_PLACA
    expect(gargalo.min[0]).toBeGreaterThanOrEqual(faceDeDentro - 1) // não passa para fora da placa
    expect(gargalo.min[0]).toBeLessThan(faceDeDentro + 40) // e termina junto dela
    expect(tampa.min[0]).toBeGreaterThanOrEqual(faceDeDentro)
    // a tampa (a ponta de trás do gargalo) fica dentro do retângulo da placa (y e z): a placa a esconde por inteiro
    expect(tampa.min[1]).toBeGreaterThan(placa.min[1])
    expect(tampa.max[1]).toBeLessThan(placa.max[1])
    expect(tampa.min[2]).toBeGreaterThan(placa.min[2])
    expect(tampa.max[2]).toBeLessThan(placa.max[2])
    expect(gargalo.min[2]).toBeGreaterThan(placa.min[2]) // o gargalo, no centro
    expect(gargalo.max[2]).toBeLessThan(placa.max[2])
    // o outro fim do gargalo entra no tanque (pela traseira, junto ao topo)
    expect(gargalo.max[0]).toBeGreaterThan(tanque.min[0])
    expect(gargalo.max[0]).toBeLessThan(tanque.min[0] + 60)
    expect(gargalo.max[1]).toBeLessThan(tanque.max[1])
  })

  it('a placa abre (gira 85° em torno da borda de baixo) e deixa a tampa à mostra', () => {
    const forma = mec.formas.placa_traseira_basculante
    const t = forma.anim!.placa.transf
    expect(t).toHaveLength(1)
    expect(t[0].fonte).toBe('placa_traseira')
    expect(t[0].rot.eixo).toEqual([0, 0, 1])
    expect(t[0].rot.ate - t[0].rot.de).toBeCloseTo(85, 0)
    const pivo = t[0].rot.c
    expect(pivo[1]).toBeCloseTo(placa.min[1] + 6, -1) // a dobradiça é a borda de baixo da placa
    // a placa (grupo "placa") fechada cobre a tampa; aberta, todos os seus pontos ficam abaixo da tampa
    const doGrupo = forma.prims.filter((p) => p.g === 'placa' && p.p === 'caixa')
    const pontos = (f: number) => {
      const m = matrizDoGrupo(t as never, () => f)
      return doGrupo.flatMap((p) => {
        const [cx, cy, cz] = p.c!
        const [dx, dy, dz] = p.d!
        return [-1, 1].flatMap((sx) => [-1, 1].flatMap((sy) => [-1, 1].map((sz) => new Vector3(cx + sx * dx / 2, cy + sy * dy / 2, cz + sz * dz / 2).multiplyScalar(0.001).applyMatrix4(m).multiplyScalar(1000))))
      })
    }
    const fechada = pontos(0)
    const aberta = pontos(1)
    expect(Math.max(...fechada.map((v) => v.y))).toBeGreaterThan(tampa.max[1]) // fechada, ela cobre a tampa (y)
    expect(Math.min(...fechada.map((v) => v.x))).toBeLessThan(tampa.min[0])
    expect(Math.max(...aberta.map((v) => v.y))).toBeLessThan(tampa.min[1]) // aberta, ficou toda abaixo da tampa
    // fechada, nenhum ponto da placa passa à frente da tampa; aberta, ela vai para trás
    expect(Math.min(...aberta.map((v) => v.x))).toBeLessThan(Math.min(...fechada.map((v) => v.x)) - 50)
  })

  it('as linhas de combustível chegam ao tanque', () => {
    for (const id of ['comb_tanque_bomba', 'comb_retorno']) {
      const l = linhaPorId.get(id)!
      const ponta = id === 'comb_retorno' ? l.pontos[l.pontos.length - 1] : l.pontos[0]
      for (const i of [0, 1, 2]) {
        expect(ponta[i], `${id} [${i}]`).toBeGreaterThanOrEqual(tanque.min[i] - 5)
        expect(ponta[i], `${id} [${i}]`).toBeLessThanOrEqual(tanque.max[i] + 5)
      }
    }
  })
})

describe('painel de instrumentos como no vídeo', () => {
  const zc = (id: string) => centro(interior.limites[id])[2]

  it('da esquerda para a direita: temperatura, combustível, velocímetro e conta-giros', () => {
    // o motorista olha para +x: a esquerda dele é -z
    expect(zc('indicador_temperatura')).toBeLessThan(zc('indicador_combustivel'))
    expect(zc('indicador_combustivel')).toBeLessThan(zc('velocimetro'))
    expect(zc('velocimetro')).toBeLessThan(zc('conta_giros'))
    // os quatro dentro do quadro e sem se sobrepor
    const ordem = ['indicador_temperatura', 'indicador_combustivel', 'velocimetro', 'conta_giros'].map((id) => interior.limites[id])
    for (let i = 0; i + 1 < ordem.length; i++) expect(ordem[i + 1].min[2]).toBeGreaterThanOrEqual(ordem[i].max[2])
  })

  it('velocímetro até 220 km/h (com hodômetro) e conta-giros até 6000 rpm', () => {
    expect(FUNDO.velocidade).toBe(220)
    expect(FUNDO.rpm).toBe(6000)
    const texto = (id: string) => interior.formas[id].prims.filter((p) => p.p === 'texto').map((p) => p.texto)
    expect(texto('velocimetro')).toContain('220')
    expect(texto('velocimetro')).toContain('000000') // hodômetro
    expect(texto('conta_giros')).toContain('6')
    expect(texto('conta_giros')).toContain('X1000')
    for (const id of ['velocimetro', 'conta_giros']) expect(interior.formas[id].anim!.ponteiro.transf[0].rot.ate).toBe(270)
    expect(interior.formas.velocimetro.anim!.ponteiro.transf[0].fonte).toBe('velocidade')
    expect(interior.formas.conta_giros.anim!.ponteiro.transf[0].fonte).toBe('rpm')
  })

  it('iluminação verde e comandos de luz giratórios à esquerda do quadro', () => {
    const luz = JSON.stringify(interior.formas.velocimetro.anim!.marcas)
    expect(luz.toLowerCase()).toMatch(/#7dffa0/)
    const quadro = interior.limites.moldura_instrumentos
    for (const id of ['botao_reostato', 'comando_luzes_giratorio']) {
      expect(centro(interior.limites[id])[2], id).toBeLessThan(quadro.min[2] + 20) // à esquerda do quadro
      expect(interior.formas[id].prims.some((p) => p.p === 'cil'), id).toBe(true) // botão redondo
    }
  })
})

describe('vidros conforme o catálogo do Diplomata SE 1989', () => {
  const catalogoArquivo = raiz + 'data/catalogo_gm.json'
  const temT18 = configuracao.opcionais.includes('T18')

  it('o carro configurado não leva a opção T18 (vidros elétricos): o vidro é de manivela, sem motor nem interruptores nas portas', () => {
    const ids = pecas.map((p) => p.id)
    if (!temT18) {
      for (const lado of ['diant', 'tras']) expect(ids).toContain(`manivela_vidro_${lado}_e`)
      expect(ids.filter((i) => /(motor|interruptor|maquina_eletrica).*vidro|vidro.*(motor|eletric)/.test(i))).toEqual([])
    } else {
      expect(ids.filter((i) => /motor.*vidro/.test(i)).length).toBeGreaterThan(0)
    }
  })

  it.skipIf(!existsSync(catalogoArquivo))('o catálogo dá reguladores "c/ cabo s/ motor" -T18 para este carro (a manivela é a regra); sem T18 na configuração', () => {
    const catalogo = JSON.parse(readFileSync(catalogoArquivo, 'utf-8')) as CatalogoGm
    const reguladores = catalogo.itens.filter((i) => /REGULADOR do vidro da janela (dianteira|traseira) \(c\/ cabo s\/ motor\)/.test(i.descricao))
    const aplicam = reguladores.filter((i) => situacao(i) === 'aplica')
    expect(aplicam.length).toBeGreaterThan(0)
    expect(aplicam.every((i) => /-T18/.test(i.aplicacao ?? ''))).toBe(true) // aplicam justamente por NÃO ter a opção T18
    expect(temT18).toBe(false)
  })
})

describe('A/C sem filtro secador', () => {
  it('nenhuma peça nem linha filtro_secador (o carro tem acumulador na sucção)', () => {
    expect(pecas.some((p) => /filtro_secador/.test(p.id))).toBe(false)
    expect(linhaPorId.has('ac_liquido_secador')).toBe(false)
    expect([...linhaPorId.values()].some((l) => [l.origem, l.destino].includes('filtro_secador'))).toBe(false)
    expect(Object.keys(mec.formas)).not.toContain('filtro_secador')
  })
})

describe('exterior (fotos): emblemas, molduras laterais, para-choques e lanternas', () => {
  const textos = (id: string) => (porId.get(id) ? (ler<{ formas: Record<string, Forma> }>('data/acabamento.json').formas[id]?.prims ?? []).filter((p) => p.p === 'texto').map((p) => p.texto) : [])

  it('"4.1/S" à esquerda e "CHEVROLET" à direita da tampa (vista por trás: +z à esquerda); "Diplomata SE" na porta dianteira', () => {
    expect(textos('emblema_41s_tampa')).toEqual(['4.1/S'])
    expect(textos('emblema_chevrolet_tampa')).toEqual(['CHEVROLET'])
    expect(textos('emblema_diplomata_se')).toEqual(['DIPLOMATA SE'])
    const z = (id: string) => (porId.get(id)!.geo as { pos: number[] }).pos[2]
    expect(z('emblema_41s_tampa')).toBeGreaterThan(0)
    expect(z('emblema_chevrolet_tampa')).toBeLessThan(0)
    expect((porId.get('emblema_diplomata_se')!.geo as { pos: number[] }).pos[0]).toBeGreaterThan(0) // a frente: na porta dianteira
    expect(porId.has('emblema_diplomata')).toBe(false) // o emblema antigo do painel traseiro saiu
  })

  it('só texto genérico em relevo: nada de logotipo de marca', () => {
    const acab = ler<{ formas: Record<string, Forma> }>('data/acabamento.json').formas
    for (const id of ['emblema_41s_tampa', 'emblema_chevrolet_tampa', 'emblema_diplomata_se']) expect(acab[id].prims.every((p) => p.p === 'texto'), id).toBe(true)
  })

  it('molduras laterais largas (paralama, duas portas e quarto), friso nos para-choques e faixa central das lanternas', () => {
    for (const id of ['moldura_lateral_paralama_e', 'moldura_lateral_diant_e', 'moldura_lateral_tras_e', 'moldura_lateral_quarto_e',
      'moldura_para_choque_diant', 'moldura_para_choque_tras', 'lanterna_tras_faixa']) expect(porId.has(id), id).toBe(true)
    // molduras das portas abrem com elas
    expect((porId.get('moldura_lateral_diant_e') as { abertura?: string }).abertura).toBe('porta_diant_e')
    expect((porId.get('moldura_lateral_tras_e') as { abertura?: string }).abertura).toBe('porta_tras_e')
  })

  it('rodas: a do catálogo fica, porque a roda de liga (PD8) é opcional que a configuração do carro não traz', () => {
    expect(configuracao.opcionais).not.toContain('PD8')
    expect(configuracao.opcionais).not.toContain('NX8')
  })
})
