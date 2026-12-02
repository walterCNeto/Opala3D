import { Component, useMemo, type ReactNode } from 'react'
import { Box3, Vector3, Euler, DoubleSide, FrontSide, type Mesh, type Material } from 'three'
import { Outlines, useGLTF } from '@react-three/drei'
import type { ThreeEvent } from '@react-three/fiber'
import type { Peca } from './data'
import { MM, centroSistema, corDe, useClipping } from './scene'
import { useStore } from './store'

const RAD = Math.PI / 180
const ID_CASCA = new Set(['monobloco', 'assoalho'])

function Forma({ geo }: { geo: Peca['geo'] }) {
  switch (geo.tipo) {
    case 'box':
      return <boxGeometry args={geo.dim!.map((d) => d * MM) as [number, number, number]} />
    case 'cyl':
      return <cylinderGeometry args={[geo.r! * MM, geo.r! * MM, geo.h! * MM, 24]} />
    default:
      return <sphereGeometry args={[geo.r! * MM, 20, 14]} />
  }
}

/** Tamanho (m) da bounding box local de geo, antes da rotação. */
function tamanhoGeo(geo: Peca['geo']): [number, number, number] {
  if (geo.tipo === 'box') return geo.dim!.map((d) => d * MM) as [number, number, number]
  if (geo.tipo === 'cyl') return [2 * geo.r! * MM, geo.h! * MM, 2 * geo.r! * MM]
  return [2 * geo.r! * MM, 2 * geo.r! * MM, 2 * geo.r! * MM]
}

function Placeholder({ p, selecionada }: { p: Peca; selecionada: boolean }) {
  const raioX = useStore((s) => s.raioX)
  const planos = useClipping()
  const casca = ID_CASCA.has(p.id)
  const transp = raioX && casca
  const monobloco = p.id === 'monobloco'
  return (
    <mesh
      // em raio-X a casca não bloqueia o clique nas peças internas
      raycast={transp ? () => null : undefined}
    >
      <Forma geo={p.geo} />
      <meshStandardMaterial
        color={corDe(p.sistema)}
        metalness={monobloco ? 0.7 : 0.35}
        roughness={monobloco ? 0.35 : 0.55}
        transparent={transp}
        opacity={transp ? 0.12 : 1}
        depthWrite={!transp}
        clippingPlanes={planos}
        side={casca ? DoubleSide : FrontSide}
      />
      {selecionada && <Outlines thickness={3} screenspace color="#ffb000" />}
    </mesh>
  )
}

function GlbPeca({ p, selecionada }: { p: Peca; selecionada: boolean }) {
  const [arquivo, node] = p.glb!.split('#')
  const { scene } = useGLTF(`${import.meta.env.BASE_URL}models/${arquivo}`)
  const planos = useClipping()
  const raioX = useStore((s) => s.raioX)

  const { obj, escala, offset } = useMemo(() => {
    const alvo = node ? scene.getObjectByName(node) : scene
    if (!alvo) throw new Error(`node ${node} não encontrado em ${arquivo}`)
    const o = alvo.clone(true)
    o.position.set(0, 0, 0)
    o.rotation.set(0, 0, 0)
    o.scale.set(1, 1, 1)
    o.updateMatrixWorld(true)
    const box = new Box3().setFromObject(o)
    const size = box.getSize(new Vector3())
    const centro = box.getCenter(new Vector3())
    const alvoTam = tamanhoGeo(p.geo)
    const esc = new Vector3(
      size.x > 1e-9 ? alvoTam[0] / size.x : 1,
      size.y > 1e-9 ? alvoTam[1] / size.y : 1,
      size.z > 1e-9 ? alvoTam[2] / size.z : 1,
    )
    o.traverse((c) => {
      const m = c as Mesh
      if (m.isMesh) m.material = (m.material as Material).clone()
    })
    return { obj: o, escala: esc, offset: centro.multiply(esc).negate() }
  }, [scene, node, arquivo, p.geo])

  const transp = raioX && ID_CASCA.has(p.id)
  useMemo(() => {
    obj.traverse((c) => {
      const m = c as Mesh
      if (!m.isMesh) return
      const mat = m.material as Material
      mat.clippingPlanes = planos ?? null
      mat.transparent = transp
      mat.opacity = transp ? 0.12 : 1
      mat.depthWrite = !transp
      mat.needsUpdate = true
    })
  }, [obj, planos, transp])

  return (
    <group>
      <group position={offset}>
        <primitive object={obj} scale={escala} />
      </group>
      {selecionada && (
        <mesh>
          <boxGeometry args={tamanhoGeo(p.geo)} />
          <meshBasicMaterial color="#ffb000" wireframe />
        </mesh>
      )}
    </group>
  )
}

class Fallback extends Component<{ fallback: ReactNode; children: ReactNode; id: string }, { erro: boolean }> {
  state = { erro: false }
  static getDerivedStateFromError() {
    return { erro: true }
  }
  componentDidCatch(e: unknown) {
    console.warn(`[Part] glb de ${this.props.id} indisponível, usando placeholder`, e)
  }
  render() {
    return this.state.erro ? this.props.fallback : this.props.children
  }
}

export function Part({ p }: { p: Peca }) {
  const visivel = useStore((s) => s.visiveis[p.sistema])
  const explodir = useStore((s) => s.explodir)
  const selecionada = useStore((s) => s.selecionada === p.id)
  const selecionar = useStore((s) => s.selecionar)

  const posicao = useMemo(() => {
    const pos = new Vector3(...p.geo.pos).multiplyScalar(MM)
    const dir = pos.clone().sub(centroSistema[p.sistema])
    return pos.addScaledVector(dir, explodir * 1.5)
  }, [p, explodir])
  const rot = useMemo(() => {
    const r = p.geo.rot ?? [0, 0, 0]
    return new Euler(r[0] * RAD, r[1] * RAD, r[2] * RAD)
  }, [p])

  if (!visivel) return null
  const clique = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    selecionar(p.id)
  }
  const placeholder = <Placeholder p={p} selecionada={selecionada} />
  return (
    <group position={posicao} rotation={rot} onClick={clique}>
      {p.glb ? (
        <Fallback id={p.id} fallback={placeholder}>
          <GlbPeca p={p} selecionada={selecionada} />
        </Fallback>
      ) : (
        placeholder
      )}
    </group>
  )
}
