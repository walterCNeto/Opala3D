import { useEffect, useRef, type ReactNode } from 'react'
import { useThree } from '@react-three/fiber'
import type { Group } from 'three'
import { precompilarTransparentes } from './precompilar'
import { LIFT_H } from './scene'
import { useFocoElevador } from './useFoco'

const COL_Z = 1.45
const aco = '#5d6670'
const amarelo = '#d9a400'

/** Braço de elevador: caixa de (x0,z0) até (x1,z1), na altura y (relativa ao carro erguido). */
function Braco({ de, para, y = 0.1 }: { de: [number, number]; para: [number, number]; y?: number }) {
  const dx = para[0] - de[0]
  const dz = para[1] - de[1]
  const len = Math.hypot(dx, dz)
  return (
    <group>
      <mesh position={[(de[0] + para[0]) / 2, y, (de[1] + para[1]) / 2]} rotation={[0, Math.atan2(-dz, dx), 0]}>
        <boxGeometry args={[len, 0.1, 0.12]} />
        <meshStandardMaterial color={amarelo} roughness={0.6} />
      </mesh>
      <mesh position={[para[0], y + 0.08, para[1]]}>
        <cylinderGeometry args={[0.07, 0.07, 0.07, 20]} />
        <meshStandardMaterial color="#222" roughness={0.9} />
      </mesh>
    </group>
  )
}

/** Parte do elevador: entra no teste de obstrução da câmera e pode ser esmaecida no foco. */
function Elevador({ children }: { children: ReactNode }) {
  const ref = useRef<Group>(null)
  const get = useThree((s) => s.get)
  useFocoElevador(ref)
  useEffect(() => {
    const { gl, camera, scene } = get()
    if (ref.current) precompilarTransparentes(gl, ref.current, camera, scene)
  }, [get])
  return (
    <group ref={ref} userData={{ elevador: true }}>
      {children}
    </group>
  )
}

/** Piso + elevador de 2 colunas; os filhos (o carro) ficam no grupo erguido em LIFT_H. */
export function Workshop({ children }: { children: ReactNode }) {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[16, 16]} />
        <meshStandardMaterial color="#8a8d90" roughness={0.95} />
      </mesh>
      <gridHelper args={[16, 32, '#6c6f72', '#7b7e81']} position={[0, 0.002, 0]} />

      <Elevador>
        {[-1, 1].map((s) => (
          <group key={s} position={[0, 0, s * COL_Z]}>
            <mesh position={[0, 0.02, 0]}>
              <boxGeometry args={[0.9, 0.04, 0.6]} />
              <meshStandardMaterial color="#444a50" />
            </mesh>
            <mesh position={[0, 1.5, 0]}>
              <boxGeometry args={[0.22, 3, 0.3]} />
              <meshStandardMaterial color={aco} metalness={0.4} roughness={0.5} />
            </mesh>
          </group>
        ))}
      </Elevador>

      {/* grupo do carro: offset em y */}
      <group position={[0, LIFT_H, 0]}>
        <Elevador>
          {[-1, 1].map((s) => (
            <group key={s}>
              <mesh position={[0, 0.1, s * COL_Z]}>
                <boxGeometry args={[0.3, 0.3, 0.36]} />
                <meshStandardMaterial color={amarelo} roughness={0.6} />
              </mesh>
              <Braco de={[0, s * (COL_Z - 0.15)]} para={[0.95, s * 0.72]} />
              <Braco de={[0, s * (COL_Z - 0.15)]} para={[-0.95, s * 0.72]} />
            </group>
          ))}
        </Elevador>
        {children}
      </group>
    </group>
  )
}
