import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { construir, leituraCerta, vetorLeitura, type Forma, type Malhas, type Prim } from '../src/acabamento_geom'
import { pecas } from '../src/data'

const raiz = fileURLToPath(new URL('..', import.meta.url))
const ler = <T,>(caminho: string): T => JSON.parse(readFileSync(raiz + caminho, 'utf-8')) as T
type Texto = Extract<Prim, { p: 'texto' }>
const ARQUIVOS = ['acabamento', 'interior', 'mecanica20', 'eletrica21'] as const
const formasDe = (a: string) => ler<{ formas: Record<string, Forma> }>(`data/${a}.json`).formas
const textos = ARQUIVOS.flatMap((a) =>
  Object.entries(formasDe(a)).flatMap(([id, f]) => f.prims.filter((p): p is Texto => p.p === 'texto').map((p) => ({ arq: a, id, p }))),
)
const SEM_MALHAS: Malhas = { vidros: {}, contornos: {}, ancoras: {} }
const dot = (a: number[], b: number[]) => a.reduce((s, v, i) => s + v * b[i], 0)

describe('texto em relevo: lê certo visto de fora', () => {
  it('há textos nos quatro arquivos de formas (os emblemas, o painel e a caixa de fusíveis)', () => {
    expect(new Set(textos.map((t) => t.arq))).toEqual(new Set(['acabamento', 'interior', 'eletrica21']))
    expect(textos.length).toBeGreaterThan(20)
  })

  it('o vetor de leitura de cada texto aponta para a direita de quem olha a face de fora', () => {
    const erros = textos.filter((t) => dot(vetorLeitura(t.p), leituraCerta(t.p)) <= 0).map((t) => `${t.id}: ${t.p.texto}`)
    expect(erros).toEqual([])
  })

  it('traseira: "4.1/S" e "CHEVROLET" correm para +z, a direita de quem olha de trás (face para -x)', () => {
    for (const id of ['emblema_41s_tampa', 'emblema_chevrolet_tampa']) {
      const p = formasDe('acabamento')[id].prims[0] as Texto
      expect(p.relevo, id).toBeLessThan(0)
      expect(vetorLeitura(p), id).toEqual([0, 0, 1])
    }
  })

  it('traseira (foto externo_traseira.jpg): olhando por trás, "4.1/S" à esquerda da fechadura (z < 0) e "CHEVROLET" à direita (z > 0)', () => {
    // quem olha para +x tem +z à direita
    const c = (id: string) => (formasDe('acabamento')[id].prims[0] as Texto).c[2]
    const fechadura = (pecas.find((p) => p.id === 'fechadura_externa_tampa')!.geo as { pos: number[] }).pos[2]
    expect(c('emblema_41s_tampa')).toBeLessThan(fechadura)
    expect(c('emblema_chevrolet_tampa')).toBeGreaterThan(fechadura)
  })

  it('"Diplomata SE": no lado E lê-se para -x e no D para +x, cada lado com o próprio texto (não é o espelho)', () => {
    const f = formasDe('acabamento')
    const e = f.emblema_diplomata_se.prims[0] as Texto
    const d = f.emblema_diplomata_se_dir.prims[0] as Texto
    expect([e.texto, d.texto]).toEqual(['DIPLOMATA SE', 'DIPLOMATA SE'])
    expect(vetorLeitura(e)).toEqual([-1, 0, 0])
    expect(vetorLeitura(d)).toEqual([1, 0, 0])
    expect(Math.sign(e.relevo)).toBe(-1)
    expect(Math.sign(d.relevo)).toBe(1)
    expect(e.c[2]).toBe(-d.c[2])
    const por = new Map(pecas.map((p) => [p.id, p]))
    expect(por.get('emblema_diplomata_se_dir')).toMatchObject({ abertura: 'porta_diant_d', hospedeiro: 'porta_diant_externo_d', espelhar: false })
  })

  it('nenhuma peça com texto é espelhada para gerar o outro lado (o texto viraria letra ao contrário)', () => {
    const comTexto = new Set(textos.map((t) => t.id))
    const espelhadas = pecas.filter((p) => comTexto.has(p.forma ?? p.id) && p.espelhar !== false).map((p) => p.id)
    expect(espelhadas).toEqual([])
    expect(pecas.some((p) => p.id.endsWith('_d') && comTexto.has(p.id.slice(0, -2) + '_e'))).toBe(false)
  })

  it('na geometria: o texto vai do ponto inicial no sentido da leitura e as letras não saem espelhadas ("L": haste à esquerda, base inteira)', () => {
    const casos: { plano: 'yz' | 'xy'; relevo: number; sentido: 1 | -1 }[] = [
      { plano: 'yz', relevo: -2, sentido: 1 }, // traseira
      { plano: 'xy', relevo: -1.5, sentido: -1 }, // lateral E
      { plano: 'xy', relevo: 1.5, sentido: 1 }, // lateral D
      { plano: 'yz', relevo: -0.7, sentido: 1 }, // painel e fusíveis, voltados para o habitáculo
    ]
    for (const c of casos) {
      const prim: Texto = { p: 'texto', texto: 'L', c: [100, 50, 200], alt: 70, plano: c.plano, sentido: c.sentido, relevo: c.relevo, m: 'cromo' }
      expect(dot(vetorLeitura(prim), leituraCerta(prim)), JSON.stringify(c)).toBeGreaterThan(0)
      const eixo = c.plano === 'yz' ? 2 : 0
      const leitura = (c.plano === 'yz' ? 1 : 1) * c.sentido
      const pos = construir({ prims: [prim] }, SEM_MALHAS)[0].geometria.getAttribute('position')
      const alto: number[] = []
      const baixo: number[] = []
      for (let i = 0; i < pos.count; i++) {
        const y = pos.getY(i) * 1000
        const t = ([pos.getX(i), pos.getY(i), pos.getZ(i)][eixo] * 1000 - prim.c[eixo]) * leitura // posição ao longo da leitura
        ;(y > prim.c[1] + 70 - 8 ? alto : y < prim.c[1] + 8 ? baixo : []).push(t)
      }
      const media = (v: number[]) => v.reduce((s, x) => s + x, 0) / v.length
      expect(Math.min(...alto, ...baixo), JSON.stringify(c)).toBeGreaterThanOrEqual(-0.01) // corre para o lado certo a partir de c
      expect(media(alto), JSON.stringify(c)).toBeLessThan(media(baixo) - 10) // o topo do L só tem a haste (começo); a base vai até o fim
    }
  })
})
