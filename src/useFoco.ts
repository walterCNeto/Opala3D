import { useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Mesh, type Object3D } from 'three'
import { ID_CASCA, OPACIDADE_RAIOX } from './enquadrar'
import { OPACIDADE_ESMAECIDA, idsEmFoco, passoFoco } from './foco'
import { useStore } from './store'

const semRaycast = () => {}

/**
 * Aplica a opacidade às malhas do grupo. É chamada a cada quadro: raio-X, corte e a chegada do glb
 * trocam os materiais.
 */
function aplicar(grupo: Object3D | null, opacidade: number, semClique: boolean) {
  const transparente = opacidade < 1
  grupo?.traverse((o) => {
    const malha = o as Mesh
    if (!malha.isMesh) return
    // só a chapa: o contorno e a caixa de seleção não têm emissive
    const materiais = [malha.material].flat().filter((m) => 'emissive' in m)
    if (!materiais.length) return
    for (const m of materiais) {
      if (m.transparent !== transparente) m.needsUpdate = true
      m.transparent = transparente
      m.opacity = opacidade
      m.depthWrite = !transparente
    }
    malha.raycast = semClique ? semRaycast : Mesh.prototype.raycast
  })
}

/** Esmaece a peça fora de foco e tira dela o clique. */
export function useFoco(grupo: RefObject<Object3D | null>, id: string) {
  const fator = useRef(1)

  useFrame((_, dt) => {
    const { isolado, destaque, raioX } = useStore.getState()
    const ids = idsEmFoco(isolado, destaque, performance.now())
    const alvo = !ids || ids.includes(id) ? 1 : OPACIDADE_ESMAECIDA
    if (alvo === 1 && fator.current === 1) return
    fator.current = passoFoco(fator.current, alvo, dt)

    // tudo é derivado do estado atual (e não guardado): raio-X e corte mudam durante o foco
    const raioXAqui = raioX && ID_CASCA.has(id)
    const opacidade = Math.min(raioXAqui ? OPACIDADE_RAIOX : 1, fator.current)
    aplicar(grupo.current, opacidade, alvo < 1 || raioXAqui)
  })
}

/** Esmaece o elevador durante o foco quando não houve ângulo sem ele na frente. */
export function useFocoElevador(grupo: RefObject<Object3D | null>) {
  const fator = useRef(1)

  useFrame((_, dt) => {
    const { isolado, destaque, elevadorNaFrente } = useStore.getState()
    const emFoco = idsEmFoco(isolado, destaque, performance.now())
    const alvo = emFoco && elevadorNaFrente ? OPACIDADE_ESMAECIDA : 1
    if (alvo === 1 && fator.current === 1) return
    fator.current = passoFoco(fator.current, alvo, dt)
    aplicar(grupo.current, fator.current, alvo < 1)
  })
}
