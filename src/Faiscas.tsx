import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import type { Group } from 'three'
import { pecas } from './data'
import { faiscando } from './motor'
import { MM } from './scene'
import { useStore } from './store'
import { useMotor } from './useMotor'

/** Avança o ângulo do virabrequim enquanto o motor gira. */
export function Relogio() {
  // o limite evita um salto grande quando a aba volta de segundo plano
  useFrame((_, dt) => useMotor.getState().avancar(Math.min(dt, 0.1)))
  return null
}

const velas = pecas.find((p) => p.id === 'velas')!
// do eletrodo ao terminal, como a peça foi modelada (pecas_cad/_motor.py)
const TERMINAL: [number, number, number] = [0, 36, 85]
const semClique = () => null

/** Clarão no eletrodo (sempre à vista) e no terminal da vela do cilindro que acabou de explodir. */
export function Faiscas() {
  const grupos = useRef<(Group | null)[]>([])
  const visivel = useStore((s) => s.visiveis[velas.sistema] && s.explodir === 0)

  useFrame(() => {
    const { angulo, girando } = useMotor.getState()
    velas.instancias!.forEach((v, k) => {
      const g = grupos.current[k]
      // parado no zero, o motor não mostra faísca; posicionado à mão, mostra
      if (g) g.visible = (girando || angulo !== 0) && faiscando(angulo, v.cil)
    })
  })

  if (!visivel) return null
  return (
    <group>
      {velas.instancias!.map((v, k) => (
        <group
          key={v.cil}
          ref={(g) => {
            grupos.current[k] = g
          }}
          visible={false}
          position={[(velas.geo.pos[0] + v.pos[0]) * MM, velas.geo.pos[1] * MM, velas.geo.pos[2] * MM]}
        >
          <mesh raycast={semClique} renderOrder={10}>
            <sphereGeometry args={[0.008, 16, 12]} />
            <meshBasicMaterial color="#fff3b0" transparent depthTest={false} toneMapped={false} />
          </mesh>
          {/* halo sem teste de profundidade: o clarão aparece mesmo com o cabeçote na frente */}
          <mesh raycast={semClique} renderOrder={9}>
            <sphereGeometry args={[0.024, 20, 14]} />
            <meshBasicMaterial color="#ff9d00" transparent opacity={0.55} depthTest={false} depthWrite={false} toneMapped={false} />
          </mesh>
          <mesh raycast={semClique} position={[TERMINAL[0] * MM, TERMINAL[1] * MM, TERMINAL[2] * MM]}>
            <sphereGeometry args={[0.022, 16, 12]} />
            <meshBasicMaterial color="#ff9d00" transparent opacity={0.75} depthWrite={false} toneMapped={false} />
          </mesh>
        </group>
      ))}
    </group>
  )
}
