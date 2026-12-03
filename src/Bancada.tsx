/** Parte 3D da montagem: a marca do lugar da peça na mão e a câmera sobre a bancada. */
import { useEffect, type RefObject } from 'react'
import { useThree } from '@react-three/fiber'
import { Box3, Vector3, type PerspectiveCamera } from 'three'
import type { OrbitControls } from 'three-stdlib'
import { FOV, cenarioNaTela, fovParaCaber, limitarAoGalpao } from './cenario'
import { useStore } from './store'
import { useOficina } from './useOficina'
import { caixaDe, encaixa, montagemPorId, pecaPorId, pecasDe } from './montagem'
import { MM } from './scene'
import { useMontagem } from './useMontagem'

export function MarcaDoAlvo() {
  const alvo = useMontagem((s) => s.alvo)
  const perto = useMontagem((s) => !!s.arrastando && encaixa(s.arrastando.desvio))
  if (!alvo) return null
  const { centro, meio } = caixaDe(pecaPorId.get(alvo)!)
  return (
    <mesh position={centro.map((v) => v * MM) as [number, number, number]} raycast={() => null} renderOrder={10}>
      <boxGeometry args={meio.map((v) => Math.max(2 * v, 60) * MM) as [number, number, number]} />
      <meshBasicMaterial color={perto ? '#27ae60' : '#0b6fb8'} wireframe depthTest={false} />
    </mesh>
  )
}

/** A cada rodada, olha a bancada e o lado esquerdo do carro (já no chão) de cima. */
export function useCameraDaBancada(controls: RefObject<OrbitControls | null>, cancelar: () => void) {
  const rodada = useMontagem((s) => s.rodada)
  const camera = useThree((s) => s.camera) as PerspectiveCamera
  const fechada = useMontagem((s) => s.fase === 'fechado')
  // fora da bancada, a abertura volta ao normal
  useEffect(() => {
    if (!fechada || camera.fov === FOV) return
    camera.fov = FOV
    camera.updateProjectionMatrix()
  }, [fechada, camera])
  useEffect(() => {
    const c = controls.current
    if (!rodada || !c) return
    cancelar()
    const { sistema, soltas } = useMontagem.getState()
    const caixa = new Box3()
    for (const id of pecasDe(montagemPorId.get(sistema)!)) {
      const { centro } = caixaDe(pecaPorId.get(id)!)
      const lugar = new Vector3(...centro)
      caixa.expandByPoint(lugar.clone().multiplyScalar(MM))
      if (soltas[id]) caixa.expandByPoint(lugar.add(new Vector3(...soltas[id])).multiplyScalar(MM))
    }
    const meio = caixa.getCenter(new Vector3())
    const raio = Math.max(1.1, caixa.getSize(new Vector3()).length() / 2)
    // enquadra já o chão: o carro, se estiver no alto, desce para dentro da vista
    c.target.copy(meio)
    camera.position.copy(meio).add(new Vector3(0.25, 0.95, -1).normalize().multiplyScalar(raio * 2.6))
    // na oficina as treliças e as paredes encurtam a distância: a lente abre para caber o mesmo
    let fov = FOV
    if (cenarioNaTela(useStore.getState().cenario, !!useOficina.getState().partes) === 'oficina') {
      const antes = camera.position.distanceTo(c.target)
      limitarAoGalpao(camera.position, c.target)
      fov = fovParaCaber(antes, camera.position.distanceTo(c.target))
    }
    camera.fov = fov
    camera.updateProjectionMatrix()
    c.update()
  }, [rodada, controls, camera, cancelar])
}
