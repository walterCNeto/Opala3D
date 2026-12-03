/** Arrastar o volante no 3D: o giro do ponteiro em volta do centro dele vira giro da direção. */
import { useThree, type ThreeEvent } from '@react-three/fiber'
import { Vector3 } from 'three'
import type { OrbitControls } from 'three-stdlib'
import { extremos } from './chassi'
import { giroArrastado } from './volante'
import { MM } from './scene'
import { useChassi } from './useChassi'

export function useArrasteVolante(id: string) {
  const get = useThree((s) => s.get)
  if (id !== 'volante') return undefined
  return (e: ThreeEvent<PointerEvent>) => {
    // só quando o volante é a primeira coisa sob o ponteiro: o resto continua girando a câmera
    if (e.intersections[0]?.eventObject !== e.eventObject || e.nativeEvent.button !== 0) return
    e.stopPropagation()
    const { camera, gl, controls } = get()
    const orbita = controls as OrbitControls | null
    if (orbita) orbita.enabled = false
    const [a, b] = extremos('volante')
    const carro = e.eventObject.parent!
    const centro = carro.localToWorld(a.clone().add(b).multiplyScalar(MM / 2))
    // o eixo aponta para o motorista; vista do outro lado, o sentido na tela se inverte
    const doMotorista = camera.position.clone().sub(centro).dot(b.clone().sub(a)) >= 0 ? 1 : -1
    const quadro = gl.domElement.getBoundingClientRect()
    const p: Vector3 = centro.clone().project(camera)
    const cx = quadro.left + ((p.x + 1) / 2) * quadro.width
    const cy = quadro.top + ((1 - p.y) / 2) * quadro.height
    let antes = Math.atan2(e.nativeEvent.clientY - cy, e.nativeEvent.clientX - cx)
    const mover = (ev: PointerEvent) => {
      const agora = Math.atan2(ev.clientY - cy, ev.clientX - cx)
      const { volante, setVolante } = useChassi.getState()
      setVolante(volante + doMotorista * giroArrastado(antes, agora))
      antes = agora
    }
    const soltar = () => {
      window.removeEventListener('pointermove', mover)
      window.removeEventListener('pointerup', soltar)
      window.removeEventListener('pointercancel', soltar)
      if (orbita) orbita.enabled = true
    }
    window.addEventListener('pointermove', mover)
    window.addEventListener('pointerup', soltar)
    window.addEventListener('pointercancel', soltar)
  }
}
