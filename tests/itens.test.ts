import { describe, expect, it } from 'vitest'
import { BoxGeometry, Box3, DoubleSide, Mesh, MeshStandardMaterial, Plane, Vector3 } from 'three'
import { figuras, itemDoCatalogo, pecas, pecasDoItem } from '../src/data'
import { distanciaEnquadrar, intensidadePulso, ocultaPelaCasca } from '../src/enquadrar'
import { useStore } from '../src/store'

describe('itens_ref', () => {
  it('todo itens_ref existe no catálogo', () => {
    const refs = pecas.flatMap((p) => (p.itens_ref ?? []).map((ref) => ({ id: p.id, ref })))
    expect(refs.length).toBeGreaterThan(0)
    expect(refs.filter(({ ref }) => !itemDoCatalogo(ref, figuras))).toEqual([])
  })

  it('o índice reverso devolve _e e _d juntos', () => {
    expect(pecasDoItem('350', 18)).toEqual(['bandeja_inf_e', 'bandeja_inf_d'])
  })

  it('o índice reverso cobre todos os itens_ref; item sem peça devolve vazio', () => {
    for (const p of pecas)
      for (const ref of p.itens_ref ?? []) {
        const [fig, item] = ref.split(':')
        expect(pecasDoItem(fig, Number(item))).toContain(p.id)
      }
    expect(pecasDoItem('350', 9999)).toEqual([])
  })

  it('verNo3D seleciona, religa o sistema e repete o pedido', () => {
    useStore.getState().toggleSistema('susp_diant')
    useStore.getState().verNo3D(pecasDoItem('350', 18))
    const a = useStore.getState()
    expect(a.selecionada).toBe('bandeja_inf_e')
    expect(a.visiveis.susp_diant).toBe(true)
    a.verNo3D(a.destaque!.ids)
    expect(useStore.getState().destaque!.n).toBe(a.destaque!.n + 1)
  })
})

describe('enquadramento', () => {
  it('pulso dura 2 s e fica entre 0 e 1', () => {
    expect(intensidadePulso(0.25)).toBeCloseTo(1)
    expect(intensidadePulso(2)).toBe(0)
    expect(intensidadePulso(5)).toBe(0)
  })

  it('distância cresce com o raio e respeita os limites', () => {
    expect(distanciaEnquadrar(1, 45, 1.6)).toBeGreaterThan(distanciaEnquadrar(0.5, 45, 1.6))
    expect(distanciaEnquadrar(0.01, 45, 1.6)).toBe(0.9)
    expect(distanciaEnquadrar(100, 45, 1.6)).toBe(20)
  })

  it('detecta peça tapada pela casca, salvo se o corte removeu a chapa', () => {
    const chapa = new Mesh(new BoxGeometry(4, 0.01, 4), new MeshStandardMaterial({ side: DoubleSide }))
    chapa.updateMatrixWorld(true)
    const peca = new Box3(new Vector3(-0.1, -0.6, -0.1), new Vector3(0.1, -0.4, 0.1))
    expect(ocultaPelaCasca(new Vector3(0, 2, 0), peca, [chapa], null)).toBe(true)
    expect(ocultaPelaCasca(new Vector3(0, -2, 0), peca, [chapa], null)).toBe(false)
    const corte = new Plane(new Vector3(-1, 0, 0), -1) // mantém só x <= -1
    expect(ocultaPelaCasca(new Vector3(0, 2, 0), peca, [chapa], corte)).toBe(false)
  })
})
