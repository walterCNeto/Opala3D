import { useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Mesh, type Object3D } from 'three'
import { ID_CASCA, OPACIDADE_RAIOX } from './enquadrar'
import { OPACIDADE_ESMAECIDA, idsEmFoco, passoFoco } from './foco'
import { useStore } from './store'

const semRaycast = () => {}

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
    const transparente = opacidade < 1
    // percorre a cada quadro: raio-X, corte e a chegada do glb trocam os materiais
    grupo.current?.traverse((o) => {
      const malha = o as Mesh
      if (!malha.isMesh) return
      // só a chapa da peça: o contorno e a caixa de seleção não têm emissive
      const materiais = [malha.material].flat().filter((m) => 'emissive' in m)
      if (!materiais.length) return
      for (const m of materiais) {
        if (m.transparent !== transparente) m.needsUpdate = true
        m.transparent = transparente
        m.opacity = opacidade
        m.depthWrite = !transparente
      }
      malha.raycast = alvo < 1 || raioXAqui ? semRaycast : Mesh.prototype.raycast
    })
  })
}
