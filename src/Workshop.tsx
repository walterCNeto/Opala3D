import { useEffect, useLayoutEffect, useRef, type ReactNode, type RefObject } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import type { Group, Object3D } from 'three'
import { precompilarTransparentes } from './precompilar'
import type { OrbitControls } from 'three-stdlib'
import { alturaDoCarro, curso, passoElevador, seguirCarro } from './elevador'
import { LIFT_H } from './scene'
import { useStore } from './store'
import { useFocoElevador } from './useFoco'
import { chao, passoAbertura, portaNoCaminho } from './aberturas'
import { useCenario, useOficina } from './useOficina'
import { useMontagem } from './useMontagem'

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

/** Parte do elevador: entra no teste de obstrução da câmera e esmaece no foco. */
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

const FOLGA_PISO = 0.004 // m
const SUBIDA_DO_FUNIL = 1.4 / LIFT_H // do chão a ~1,6 m de boca com o carro no alto

/** O funil do coletor de óleo sobe atrás do cárter; a haste dele fica escondida sob o piso. */
function Funil({ objeto }: { objeto: Object3D }) {
  useFrame(() => {
    objeto.position.y = alturaDoCarro() * SUBIDA_DO_FUNIL
  })
  return <primitive object={objeto} />
}

/** Sobe e desce o grupo do carro conforme o checkbox, levando a câmera e o alvo dela junto. */
function useElevador(carro: RefObject<Group | null>) {
  useLayoutEffect(() => {
    carro.current!.position.y = alturaDoCarro()
  }, [carro])

  useFrame(({ camera, controls }, dt) => {
    const { elevador, abertas, carroErguido } = useStore.getState()
    const alvo = elevador ? 1 : 0
    // no chão as portas dianteiras ganham curso; para subir, o elevador espera elas voltarem
    chao.valor = passoAbertura(chao.valor, !elevador && curso.valor === 0, Math.min(dt, 0.1))
    if (curso.valor !== alvo && !(elevador && portaNoCaminho(abertas, chao.valor))) {
      const antes = alturaDoCarro()
      // o limite evita um salto grande quando a aba volta de segundo plano
      curso.valor = passoElevador(curso.valor, elevador, Math.min(dt, 0.1))
      const c = controls as OrbitControls | null
      // na montagem a câmera já olha o chão, para onde o carro vai
      if (c && useMontagem.getState().fase === 'fechado') {
        seguirCarro(camera.position, c.target, alturaDoCarro() - antes)
        c.update()
      }
    }
    // fora do bloco: uma vista de captura põe o carro no chão de uma vez (src/useInterior.ts)
    carro.current!.position.y = alturaDoCarro()
    if (curso.valor === 1) carroErguido()
  })
}

/** Cenário + elevador de 2 colunas; os filhos (o carro) ficam no grupo que o elevador ergue. */
export function Workshop({ children }: { children: ReactNode }) {
  const carro = useRef<Group>(null)
  useElevador(carro)
  const modo = useCenario()
  const partes = useOficina((s) => s.partes)
  const oficina = modo === 'oficina' ? partes : null
  return (
    <group>
      {modo === 'simples' && (
        <>
          <mesh rotation={[-Math.PI / 2, 0, 0]}>
            <planeGeometry args={[16, 16]} />
            <meshStandardMaterial color="#8a8d90" roughness={0.95} />
          </mesh>
          <gridHelper args={[16, 32, '#6c6f72', '#7b7e81']} position={[0, 0.002, 0]} />
        </>
      )}
      {oficina && (
        <>
          {/* o piso fica 4 mm abaixo do zero: a sombra de contato precisa desse vão */}
          <group position={[0, -FOLGA_PISO, 0]}>
            <primitive object={oficina.cenario} />
          </group>
          <Funil objeto={oficina.funil} />
          <Elevador key="oficina">
            <primitive object={oficina.elevFixo} />
          </Elevador>
        </>
      )}

      {!oficina && (
      <Elevador key="simples">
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
      )}

      {/* grupo do carro: a altura é do useElevador */}
      <group ref={carro}>
        {oficina && (
          <Elevador key="oficina">
            <primitive object={oficina.elevCarro} />
          </Elevador>
        )}
        {!oficina && (
        <Elevador key="simples">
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
        )}
        {children}
      </group>
    </group>
  )
}
