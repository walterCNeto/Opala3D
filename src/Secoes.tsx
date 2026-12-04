import { useEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import {
  Box3,
  Color,
  Group,
  Mesh,
  Plane,
  PlaneGeometry,
  SRGBColorSpace,
  type MeshStandardMaterial,
  type Object3D,
  type Texture,
  type WebGLRenderer,
} from 'three'
import { planoDeCorte } from './corte'
import { pecas } from './data'
import { poupadaPeloCorte } from './motor'
import { SEM_TAMPA, contadores, coresDaTampa, materialDaTampa, quadroDaSecao } from './secao'
import { useStore } from './store'

const semClique = () => {}
/** Primeira ordem de desenho das seções: depois de todas as peças opacas. */
const ORDEM = 100

const medias = new WeakMap<Texture, Color>()
/** Cor média de uma textura (a imagem reduzida a 1 px). */
function corMedia(t: Texture): Color {
  let c = medias.get(t)
  if (!c) {
    const tela = document.createElement('canvas')
    tela.width = tela.height = 1
    const ctx = tela.getContext('2d', { willReadFrequently: true })!
    ctx.drawImage(t.image as CanvasImageSource, 0, 0, 1, 1)
    const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data
    medias.set(t, (c = new Color().setRGB(r / 255, g / 255, b / 255, SRGBColorSpace)))
  }
  return c
}

type Contador = Mesh & { origem: Mesh }

/** Objetos de desenho da seção de uma peça: dois contadores por malha e a tampa. */
type Secao = {
  grupo: Group
  contadores: Map<Mesh, Contador[]>
  tampa: Mesh<PlaneGeometry, MeshStandardMaterial>
  traco: Color
  origem?: MeshStandardMaterial
}

/** Malhas com chapa da peça (o contorno e a caixa de seleção não têm emissive). */
function chapas(grupo: Object3D) {
  const out: Mesh[] = []
  grupo.traverse((o) => {
    const m = o as Mesh
    if (m.isMesh && 'emissive' in [m.material].flat()[0]) out.push(m)
  })
  return out
}

/**
 * Preenche as faces cortadas. Os objetos ficam fora dos grupos das peças (não entram no clique, no
 * foco nem no enquadramento) e copiam a matriz da malha de origem na hora do desenho.
 */
export function Secoes() {
  const raiz = useRef<Group>(null)
  const recursos = useMemo(() => {
    const plano = new Plane()
    return { plano, materiais: contadores(plano), quadro: new PlaneGeometry(1, 1), secoes: new Map<string, Secao>() }
  }, [])
  const ordem = useMemo(() => new Map(pecas.map((p, i) => [p.id, { p, i }])), [])

  useEffect(
    () => () => {
      for (const s of recursos.secoes.values()) {
        s.grupo.removeFromParent()
        s.tampa.material.dispose()
      }
      recursos.secoes.clear()
    },
    [recursos],
  )

  function criar(id: string, i: number): Secao {
    const { material, traco } = materialDaTampa(i % 2 ? 1 : -1)
    const tampa = new Mesh(recursos.quadro, material)
    tampa.name = `secao:${id}`
    tampa.renderOrder = ORDEM + 2 * i + 1
    tampa.raycast = semClique
    // o stencil volta a zero para a próxima peça
    tampa.onAfterRender = (gl: WebGLRenderer) => gl.clearStencil()
    const grupo = new Group()
    grupo.add(tampa)
    raiz.current!.add(grupo)
    return { grupo, contadores: new Map(), tampa, traco }
  }

  function atualizarContadores(s: Secao, malhas: Mesh[], i: number) {
    for (const [malha, par] of s.contadores)
      if (!malhas.includes(malha)) {
        par.forEach((c) => c.removeFromParent())
        s.contadores.delete(malha)
      }
    for (const malha of malhas) {
      let par = s.contadores.get(malha)
      if (!par) {
        par = recursos.materiais.map((material) => {
          const c = new Mesh(malha.geometry, material) as unknown as Contador
          c.origem = malha
          c.renderOrder = ORDEM + 2 * i
          c.raycast = semClique
          c.frustumCulled = false
          c.matrixAutoUpdate = c.matrixWorldAutoUpdate = false
          c.onBeforeRender = () => c.matrixWorld.copy(c.origem.matrixWorld)
          s.grupo.add(c)
          return c
        })
        s.contadores.set(malha, par)
      }
      for (const c of par) c.geometry = malha.geometry
    }
  }

  useFrame(({ scene }) => {
    const { corteAtivo, corteX, corteEixo, poupaMoveis, secaoPreenchida } = useStore.getState()
    const ativo = corteAtivo && secaoPreenchida
    if (raiz.current) raiz.current.visible = ativo
    if (!ativo) return
    const plano = planoDeCorte(corteX, corteEixo)
    recursos.plano.copy(plano)
    // posição do plano já limitada ao curso do eixo
    const valor = -plano.constant * plano.normal[corteEixo]

    const grupos: Object3D[] = []
    scene.traverse((o) => {
      if (o.userData.pecaId) grupos.push(o)
    })
    const vistas = new Set<string>()
    const caixa = new Box3()
    for (const grupo of grupos) {
      const id = grupo.userData.pecaId as string
      const { p, i } = ordem.get(id)!
      if (SEM_TAMPA.has(id) || (poupaMoveis && poupadaPeloCorte(p))) continue
      const malhas = chapas(grupo)
      // peça esmaecida (foco) ou em raio-X fica sem tampa
      if (!malhas.length || malhas.some((m) => [m.material].flat()[0].transparent)) continue
      caixa.makeEmpty()
      for (const m of malhas) {
        m.updateWorldMatrix(true, false)
        if (!m.geometry.boundingBox) m.geometry.computeBoundingBox()
        caixa.union(m.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld))
      }
      const quadro = quadroDaSecao(caixa, valor, corteEixo)
      if (!quadro) continue

      let s = recursos.secoes.get(id)
      if (!s) recursos.secoes.set(id, (s = criar(id, i)))
      vistas.add(id)
      atualizarContadores(s, malhas, i)
      s.tampa.position.set(...quadro.pos)
      s.tampa.rotation.y = quadro.giroY
      s.tampa.scale.set(quadro.tam[0], quadro.tam[1], 1)

      // a cor é a do material principal (o da maior malha); o pulso do destaque vem junto
      const principal = malhas.reduce((a, b) =>
        b.geometry.attributes.position.count > a.geometry.attributes.position.count ? b : a,
      )
      const origem = [principal.material].flat()[0] as MeshStandardMaterial
      const m = s.tampa.material
      if (s.origem !== origem) {
        const base = origem.color.clone()
        if (origem.map?.image) base.multiply(corMedia(origem.map))
        const { cor, traco } = coresDaTampa(base)
        m.color.copy(cor)
        s.traco.copy(traco)
        s.origem = origem
      }
      m.emissive.copy(origem.emissive)
      m.emissiveIntensity = origem.emissiveIntensity
    }
    for (const [id, s] of recursos.secoes) s.grupo.visible = vistas.has(id)
  })

  return <group ref={raiz} />
}
