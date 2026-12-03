/** O que muda com o cenário: carga do oficina.glb, fundo, luz ambiente, sombra de contato e câmera. */
import { Component, Suspense, useEffect, useRef, useState, type ReactNode } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { ContactShadows, useGLTF } from '@react-three/drei'
import { CanvasTexture, Color, Mesh, PMREMGenerator, SRGBColorSpace, type Object3D, type Texture } from 'three'
import type { OrbitControls } from 'three-stdlib'
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { ARQUIVO_OFICINA, HDRI_OFICINA, limitarAoGalpao } from './cenario'
import { DRACO } from './draco'
import { curso } from './elevador'
import { useDetalhes } from './etapas'
import { useStore } from './store'
import { useChassi } from './useChassi'
import { urlModelo } from './useCarroceria'
import { useMontagem } from './useMontagem'
import { useCenario, useOficina, type PartesOficina } from './useOficina'

const semRaycast = () => {}

/** Separa o que o elevador move; o resto não recebe clique. */
export function separarOficina(raiz: Object3D): PartesOficina {
  const cenario = raiz.clone(true)
  const tirar = (nome: string) => {
    const o = cenario.getObjectByName(nome)
    if (!o) throw new Error(`oficina.glb sem o node "${nome}"`)
    o.removeFromParent()
    return o
  }
  const partes = { cenario, elevFixo: tirar('elev_fixo'), elevCarro: tirar('elev_carro'), funil: tirar('coletor_funil') }
  for (const o of [cenario, partes.funil])
    o.traverse((m) => {
      if ((m as Mesh).isMesh) m.raycast = semRaycast
    })
  return partes
}

function Modelo() {
  const { scene } = useGLTF(urlModelo(ARQUIVO_OFICINA), DRACO)
  useEffect(() => {
    useOficina.setState({ partes: separarOficina(scene), falhou: false })
  }, [scene])
  return null
}

class SemOficina extends Component<{ children: ReactNode }, { erro: boolean }> {
  state = { erro: false }
  static getDerivedStateFromError() {
    return { erro: true }
  }
  componentDidCatch(e: unknown) {
    console.warn('[cenário] oficina indisponível', e)
    useOficina.setState({ falhou: true })
  }
  render() {
    return this.state.erro ? null : this.props.children
  }
}

/** Vai dentro do Canvas: o cenário só é baixado depois do carro, e só se for escolhido. */
export function CargaOficina() {
  const querida = useStore((s) => s.cenario === 'oficina')
  const carro = useDetalhes((s) => s.pronto)
  const pronta = useOficina((s) => !!s.partes)
  return querida && carro && !pronta ? (
    <SemOficina>
      <Suspense fallback={null}>
        <Modelo />
      </Suspense>
    </SemOficina>
  ) : null
}

function gradiente() {
  const tela = document.createElement('canvas')
  tela.width = 4
  tela.height = 256
  const ctx = tela.getContext('2d')!
  const g = ctx.createLinearGradient(0, 0, 0, 256)
  g.addColorStop(0, '#eef1f4')
  g.addColorStop(0.62, '#b9c1c9')
  g.addColorStop(1, '#79828c')
  ctx.fillStyle = g
  ctx.fillRect(0, 0, 4, 256)
  const t = new CanvasTexture(tela)
  t.colorSpace = SRGBColorSpace
  return t
}

export function Fundo() {
  const modo = useCenario()
  const scene = useThree((s) => s.scene)
  useEffect(() => {
    const fundo: Texture | Color = modo === 'estudio' ? gradiente() : new Color(modo === 'oficina' ? '#6d747a' : '#cfd6dc')
    scene.background = fundo
    return () => {
      scene.background = null
      if ('isTexture' in fundo) fundo.dispose()
    }
  }, [modo, scene])
  return null
}

/**
 * Luz ambiente e reflexos (sem eles os metais PBR ficam pretos): um estúdio gerado em memória e, na
 * oficina, o HDRI do galpão quando ele chega.
 */
export function Ambiente() {
  const oficina = useCenario() === 'oficina'
  const gl = useThree((s) => s.gl)
  const scene = useThree((s) => s.scene)
  useEffect(() => {
    const pmrem = new PMREMGenerator(gl)
    let alvo = pmrem.fromScene(new RoomEnvironment(), 0.04)
    let ativo = true
    scene.environment = alvo.texture
    scene.environmentIntensity = 0.6
    if (oficina)
      new HDRLoader().load(
        `${import.meta.env.BASE_URL}${HDRI_OFICINA}`,
        (hdr) => {
          if (ativo) {
            const novo = pmrem.fromEquirectangular(hdr)
            scene.environment = novo.texture
            scene.environmentIntensity = 0.75
            alvo.dispose()
            alvo = novo
          }
          hdr.dispose()
        },
        undefined,
        (e) => console.warn('[cenário] sem o HDRI do galpão', e),
      )
    return () => {
      ativo = false
      scene.environment = null
      alvo.dispose()
      pmrem.dispose()
    }
  }, [gl, scene, oficina])
  return null
}

const ESPERA_SOMBRA = 1.1 // s parado antes de refazer: as aberturas e a explosão terminam

/** Tudo o que muda a silhueta do carro. */
function silhueta() {
  const s = useStore.getState()
  const m = useMontagem.getState()
  return JSON.stringify([
    curso.valor === 0 ? 'chao' : curso.valor === 1 ? 'alto' : 'andando',
    useDetalhes.getState().pronto,
    s.carroceria, s.explodir, s.abertas, s.visiveis, s.corteAtivo, s.isolado,
    m.fase, m.rodada, Object.keys(m.soltas).length,
    useChassi.getState().cursos,
  ])
}

/** Sombra de contato sob o carro, desenhada só quando algo muda (nada de sombra dinâmica). */
export function Sombra() {
  const modo = useCenario()
  const [chave, setChave] = useState({ n: 0, chao: false })
  const visto = useRef({ s: '', ha: 0, feito: '' })
  useFrame((_, dt) => {
    const v = visto.current
    const s = silhueta()
    if (s !== v.s) {
      v.s = s
      v.ha = 0
    } else v.ha += Math.min(dt, 0.1)
    if (v.feito !== s && v.ha >= ESPERA_SOMBRA) {
      v.feito = s
      setChave((c) => ({ n: c.n + 1, chao: curso.valor === 0 }))
    }
  })
  if (modo === 'simples') return null
  return (
    <ContactShadows
      key={`${modo}-${chave.n}`}
      frames={1}
      // o drei desfoca com um plano em y = 0: a câmera da sombra precisa ficar logo abaixo dele
      position={[0, -0.001, 0]}
      scale={[9, 7]}
      far={3.6}
      resolution={512}
      blur={2.2}
      opacity={chave.chao ? 0.7 : 0.55}
    />
  )
}

/** Na oficina, a câmera fica dentro do galpão. Vem depois dos controles, para valer no mesmo quadro. */
export function LimiteCamera() {
  const modo = useCenario()
  useFrame(({ camera, controls }) => {
    const c = controls as OrbitControls | null
    if (modo !== 'oficina' || !c) return
    if (limitarAoGalpao(camera.position, c.target)) camera.lookAt(c.target)
  })
  return null
}
