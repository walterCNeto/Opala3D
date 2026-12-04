/** Jato da bomba de aceleração: um filete de combustível descendo no duto do 1º estágio. */
import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import type { Mesh } from 'three'
import { CFG, CONJUNTOS_AUX } from './auxiliares'
import { useAuxiliares } from './useAuxiliares'
import { useTransmissao } from './useTransmissao'
import { MM } from './scene'

const C = CFG.carburador
const [BICO_X, BICO_Y] = C.bomba.bico
const COMPRIMENTO = 40

export function JatoBomba() {
  const malha = useRef<Mesh>(null)
  useFrame(() => {
    const m = malha.current
    if (!m) return
    const jato = useAuxiliares.getState().bomba.jato
    const { funcionamento, desmontado, desmontagem } = useTransmissao.getState()
    m.visible = funcionamento === 'aux_carburador' && jato > 0
    if (!m.visible) return
    // acompanha o corpo na vista explodida
    const d = desmontado === 'aux_carburador' ? CONJUNTOS_AUX.aux_carburador.deslocamento.carburador : [0, 0, 0]
    m.position.set(
      (C.pos[0] + BICO_X + d[0] * desmontagem) * MM,
      (C.pos[1] + BICO_Y - COMPRIMENTO / 2 + d[1] * desmontagem) * MM,
      (C.pos[2] + C.z + d[2] * desmontagem) * MM,
    )
    m.scale.set(jato, 1, jato)
  })
  return (
    <mesh ref={malha} visible={false} raycast={() => null}>
      <coneGeometry args={[4 * MM, COMPRIMENTO * MM, 12, 1, true]} />
      <meshBasicMaterial color="#8fd6ff" transparent opacity={0.85} depthTest={false} />
    </mesh>
  )
}
