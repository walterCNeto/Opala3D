import { existsSync, readFileSync, statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO, type Node } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshGPUInstancing, type InstancedMesh } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'
import { Box3, BoxGeometry, Matrix4, Mesh, Quaternion, Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { ARQUIVO_OFICINA, CENARIOS, HDRI_OFICINA, FOV, INTERIOR, cenarioNaTela, ehCenario, fovParaCaber, lerCenario, limitarAoGalpao } from '../src/cenario'
import { escolherVista } from '../src/enquadrar'
import { LIFT_H } from '../src/scene'

const publico = (c: string) => fileURLToPath(new URL(`../public/${c}`, import.meta.url))
const v = (x: number, y: number, z: number) => new Vector3(x, y, z)
const dentro = (p: Vector3) =>
  Math.abs(p.x) <= INTERIOR.x + 1e-9 && p.y >= INTERIOR.yMin - 1e-9 && p.y <= INTERIOR.yMax + 1e-9 && Math.abs(p.z) <= INTERIOR.z + 1e-9

describe('escolha do cenário', () => {
  it('são três, e a oficina é a padrão', () => {
    expect(CENARIOS.map((c) => c.id)).toEqual(['oficina', 'simples', 'estudio'])
    expect(lerCenario()).toBe('oficina')
    expect(ehCenario('estudio')).toBe(true)
    expect(ehCenario('garagem')).toBe(false)
  })

  it('enquanto a oficina não chega fica o simples; os outros não esperam nada', () => {
    expect(cenarioNaTela('oficina', false)).toBe('simples')
    expect(cenarioNaTela('oficina', true)).toBe('oficina')
    expect(cenarioNaTela('estudio', false)).toBe('estudio')
    expect(cenarioNaTela('simples', true)).toBe('simples')
  })
})

describe('câmera dentro do galpão', () => {
  it('dentro, nada muda', () => {
    const camera = v(5.5, 3.6, 5.5)
    const alvo = v(0, LIFT_H + 0.6, 0)
    expect(limitarAoGalpao(camera, alvo)).toBe(false)
    expect(camera.toArray()).toEqual([5.5, 3.6, 5.5])
  })

  it('fora, volta para o limite sem mudar a direção do olhar', () => {
    for (const p of [v(18, 2, 1), v(-3, 12, 4), v(2, -1.5, 2), v(6, 5, -15), v(-20, -4, 20)]) {
      const alvo = v(0.5, 2, -0.5)
      const dir = p.clone().sub(alvo).normalize()
      const camera = p.clone()
      expect(limitarAoGalpao(camera, alvo)).toBe(true)
      expect(dentro(camera), camera.toArray().join()).toBe(true)
      expect(camera.clone().sub(alvo).normalize().distanceTo(dir)).toBeLessThan(1e-6)
    }
  })

  it('o alvo arrastado para além da parede também volta, e a câmera não cola nele', () => {
    const camera = v(14, 2, 0)
    const alvo = v(11, 2, 0)
    limitarAoGalpao(camera, alvo)
    expect(dentro(alvo)).toBe(true)
    expect(camera.distanceTo(alvo)).toBeGreaterThan(0.3)
  })

  it('quando a distância encurta, a lente abre o bastante para caber o mesmo (com teto)', () => {
    expect(fovParaCaber(6, 6)).toBeCloseTo(FOV)
    const meia = (g: number) => Math.tan((g * Math.PI) / 360)
    expect(meia(fovParaCaber(8, 6)) * 6).toBeCloseTo(meia(FOV) * 8)
    expect(fovParaCaber(20, 3)).toBe(68)
  })

  it('o "ver no 3D" escolhe posições já dentro das paredes', () => {
    const peca = new Box3().setFromObject(new Mesh(new BoxGeometry(5, 1.5, 2)).translateY(2.4))
    const { para } = escolherVista(v(1, 0.8, 1).normalize(), 15, [peca], [], limitarAoGalpao)
    expect(dentro(para)).toBe(true)
  })
})

describe('oficina.glb', () => {
  type Caixa = { nome: string; raiz: string; caixa: Box3 }
  const caixas: Caixa[] = []
  const vertices: Vector3[] = [] // do mobiliário, que é uma malha só
  const nomes: string[] = []
  let texturas: { tipo: string; lado: number }[] = []
  let extensoes: string[] = []
  let instancias = 0

  const local = (n: Node) =>
    new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))

  /** Matrizes das cópias do node (uma só se ele não for instanciado). */
  function copias(n: Node): Matrix4[] {
    const inst = n.getExtension<InstancedMesh>(EXTMeshGPUInstancing.EXTENSION_NAME)
    if (!inst) return [new Matrix4()]
    const [t, r, s] = ['TRANSLATION', 'ROTATION', 'SCALE'].map((a) => inst.getAttribute(a))
    const n3 = (t ?? r ?? s)!.getCount()
    return Array.from({ length: n3 }, (_, i) =>
      new Matrix4().compose(
        new Vector3(...((t?.getElement(i, []) ?? [0, 0, 0]) as [number, number, number])),
        new Quaternion(...((r?.getElement(i, []) ?? [0, 0, 0, 1]) as [number, number, number, number])),
        new Vector3(...((s?.getElement(i, []) ?? [1, 1, 1]) as [number, number, number])),
      ),
    )
  }

  function visitar(n: Node, m: Matrix4, raiz: string) {
    const aqui = m.clone().multiply(local(n))
    const malha = n.getMesh()
    nomes.push(n.getName())
    if (malha) {
      const cs = copias(n)
      if (cs.length > 1) instancias += cs.length
      for (const c of cs) {
        const caixa = new Box3()
        for (const p of malha.listPrimitives()) {
          const a = p.getAttribute('POSITION')!
          for (let i = 0; i < a.getCount(); i++) {
            const q = new Vector3(...(a.getElement(i, [0, 0, 0]) as [number, number, number])).applyMatrix4(aqui.clone().multiply(c))
            caixa.expandByPoint(q)
            if (raiz === 'mobiliario') vertices.push(q)
          }
        }
        caixas.push({ nome: malha.getName(), raiz, caixa })
      }
    }
    for (const f of n.listChildren()) visitar(f, aqui, raiz)
  }

  beforeAll(async () => {
    const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
    const doc = await io.readBinary(new Uint8Array(readFileSync(publico(`models/${ARQUIVO_OFICINA}`))))
    for (const n of doc.getRoot().listScenes()[0].listChildren()) visitar(n, new Matrix4(), n.getName() || n.getMesh()!.getName())
    texturas = doc.getRoot().listTextures().map((t) => ({ tipo: t.getMimeType(), lado: Math.max(...t.getSize()!) }))
    extensoes = doc.getRoot().listExtensionsUsed().map((e) => e.extensionName)
  })

  const de = (raiz: string) => caixas.filter((c) => c.raiz === raiz).reduce((u, c) => u.union(c.caixa), new Box3())

  it('é leve: Draco, WebP de até 1024 px, sem KTX2, e os repetidos em instâncias', () => {
    expect(extensoes).toContain('KHR_draco_mesh_compression')
    expect(extensoes).toContain('EXT_mesh_gpu_instancing')
    expect(extensoes).not.toContain('KHR_texture_basisu')
    expect(texturas.length).toBeGreaterThan(0)
    for (const t of texturas) {
      expect(t.tipo).toBe('image/webp')
      expect(t.lado).toBeLessThanOrEqual(1024)
    }
    expect(instancias).toBeGreaterThanOrEqual(25)
    expect(statSync(publico(`models/${ARQUIVO_OFICINA}`)).size).toBeLessThan(1.5e6)
    expect(existsSync(publico(HDRI_OFICINA))).toBe(true)
  })

  it('tem os nodes que o app move', () => {
    for (const n of ['galpao', 'mobiliario', 'coletor', 'coletor_funil', 'elev_fixo', 'elev_carro']) expect(nomes).toContain(n)
  })

  it('o galpão tem piso no zero e contém o limite da câmera', () => {
    const g = de('galpao')
    expect(g.min.y).toBeCloseTo(0, 2)
    expect(g.max.x).toBeGreaterThan(INTERIOR.x)
    expect(g.max.z).toBeGreaterThan(INTERIOR.z)
    expect(g.max.y).toBeGreaterThan(INTERIOR.yMax + 1)
  })

  it('o mobiliário fica fora da área do carro, com as portas abertas', () => {
    const livre = new Box3(v(-3.9, 0.01, -4.1), v(3.9, 3.4, 4.1))
    const moveis = caixas.filter((c) => !/^(galpao|elev_|coletor|trelica|luminaria)/.test(c.raiz) && !/^(trelica|luminaria)/.test(c.nome))
    expect(moveis.length).toBeGreaterThan(15)
    for (const c of moveis.filter((m) => m.raiz !== 'mobiliario')) expect(c.caixa.intersectsBox(livre), c.nome).toBe(false)
    expect(vertices.length).toBeGreaterThan(1000)
    expect(vertices.filter((q) => livre.containsPoint(q))).toEqual([])
  })

  it('as colunas ficam ao lado do carro, o travessão acima dele erguido', () => {
    for (const nome of ['coluna_e_mesh', 'coluna_d_mesh']) {
      const c = caixas.filter((x) => x.nome === nome).reduce((u, x) => u.union(x.caixa), new Box3())
      expect(Math.min(Math.abs(c.min.z), Math.abs(c.max.z))).toBeGreaterThan(1.15)
      expect(c.max.y).toBeLessThan(INTERIOR.yMax)
    }
    expect(caixas.find((c) => c.nome === 'elev_travessao_mesh')!.caixa.min.y).toBeGreaterThan(LIFT_H + 1.5)
  })

  it('as sapatas encostam na face de baixo das longarinas e nada do elevador passa dela sob o carro', () => {
    for (const lado of ['e', 'd'])
      for (const ponta of ['diant', 'tras']) {
        const c = caixas.find((x) => x.nome === `braco_${ponta}_${lado}_mesh`)!.caixa
        expect(c.max.y).toBeCloseTo(0.235, 2)
        expect(c.min.y).toBeGreaterThan(0)
      }
  })

  it('o coletor passa por baixo do carro no chão', () => {
    expect(de('coletor').max.y).toBeLessThan(0.15)
    expect(de('coletor_funil').max.y).toBeLessThan(0.18)
  })
})
