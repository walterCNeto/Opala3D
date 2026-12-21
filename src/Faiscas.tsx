import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import type { Group } from 'three'
import { pecas } from './data'
import { acenderClaroes, mostrarClaroes } from './motor'
import { MM } from './scene'
import { useStore } from './store'
import { useMotor } from './useMotor'
import { useDetalhes } from './etapas'
import { visivelPeloSistema } from './carroceria'
import { useCarroceria } from './useCarroceria'

/** Avança o ângulo do virabrequim enquanto o motor gira. */
export function Relogio() {
  // o limite evita um salto grande quando a aba volta de segundo plano
  useFrame((_, dt) => useMotor.getState().avancar(Math.min(dt, 0.1)))
  return null
}

const velas = pecas.find((p) => p.id === 'velas')!
const monobloco = pecas.find((p) => p.id === 'monobloco')!
// do eletrodo ao terminal, como a peça foi modelada (pecas_cad/_motor.py)
const TERMINAL: [number, number, number] = [0, 36, 85]
const semClique = () => null

/** Clarão no eletrodo e no terminal da vela do cilindro que acabou de explodir. */
export function Faiscas() {
  const grupos = useRef<(Group | null)[]>([])
  const pronto = useDetalhes((s) => s.pronto)
  const propria = useCarroceria().atual === 'propria'
  const visivel = useStore((s) =>
    mostrarClaroes({
      capoAberto: propria && !!s.abertas.capo,
      raioX: s.raioX,
      corteAtivo: s.corteAtivo,
      explodir: s.explodir,
      velasVisiveis: pronto && s.visiveis[velas.sistema],
      carroceriaVisivel: visivelPeloSistema(monobloco, s.visiveis),
    }),
  )

  useFrame(() => acenderClaroes(grupos.current, velas.instancias!, useMotor.getState().angulo))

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
          <mesh raycast={semClique}>
            <sphereGeometry args={[0.008, 16, 12]} />
            <meshBasicMaterial color="#fff3b0" transparent toneMapped={false} />
          </mesh>
          <mesh raycast={semClique}>
            <sphereGeometry args={[0.024, 20, 14]} />
            <meshBasicMaterial color="#ff9d00" transparent opacity={0.55} depthWrite={false} toneMapped={false} />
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
