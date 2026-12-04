import { useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Mesh, type Object3D } from 'three'
import { curso, suave } from './elevador'
import { ID_CASCA, OPACIDADE_RAIOX } from './enquadrar'
import { OPACIDADE_ESMAECIDA, idsEmFoco, passoFoco } from './foco'
import { useStore } from './store'
import { OPACIDADE_CASCA, cascasAtivas } from './useTransmissao'

const semRaycast = () => {}

/**
 * Aplica a opacidade às malhas do grupo. É chamada a cada quadro: raio-X, corte e a chegada do glb
 * trocam os materiais.
 */
function aplicar(grupo: Object3D | null, opacidade: number, semClique: boolean) {
  grupo?.traverse((o) => {
    const malha = o as Mesh
    if (!malha.isMesh) return
    // só a chapa: o contorno e a caixa de seleção não têm emissive
    const materiais = [malha.material].flat().filter((m) => 'emissive' in m)
    if (!materiais.length) return
    for (const m of materiais) {
      // material já translúcido no arquivo (lanternas) não fica opaco quando o foco passa
      const alvo = Math.min(opacidade, (m.userData.opacidadeBase as number | undefined) ?? 1)
      if (m.transparent !== alvo < 1) m.needsUpdate = true
      m.transparent = alvo < 1
      m.opacity = alvo
      m.depthWrite = alvo === 1
    }
    malha.raycast = semClique ? semRaycast : Mesh.prototype.raycast
  })
}

/** Esmaece a peça fora de foco e tira dela o clique. */
export function useFoco(grupo: RefObject<Object3D | null>, id: string) {
  const fator = useRef(1)

  useFrame((_, dt) => {
    const { isolado, destaque, focoSolto, raioX } = useStore.getState()
    const ids = idsEmFoco(isolado, destaque, performance.now(), focoSolto)
    // a carcaça de um conjunto aberto esmaece para mostrar o interior (e deixa o clique passar)
    const casca = cascasAtivas().includes(id)
    const alvo = !ids || ids.includes(id) ? (casca ? OPACIDADE_CASCA : 1) : OPACIDADE_ESMAECIDA
    if (alvo === 1 && fator.current === 1) return
    fator.current = passoFoco(fator.current, alvo, dt)

    // tudo é derivado do estado atual (e não guardado): raio-X e corte mudam durante o foco
    const raioXAqui = raioX && ID_CASCA.has(id)
    const opacidade = Math.min(raioXAqui ? OPACIDADE_RAIOX : 1, fator.current)
    aplicar(grupo.current, opacidade, alvo < 1 || raioXAqui)
  })
}

/** Esmaece o elevador em todo foco, junto com as demais peças, e o apaga quando é desligado. */
export function useFocoElevador(grupo: RefObject<Object3D | null>) {
  const fator = useRef(1)
  // NaN: ao montar aplica de novo, porque os materiais do glb guardam o estado da montagem anterior
  const aplicada = useRef(Number.NaN)

  useFrame((_, dt) => {
    const { isolado, destaque, focoSolto } = useStore.getState()
    const alvo = idsEmFoco(isolado, destaque, performance.now(), focoSolto) ? OPACIDADE_ESMAECIDA : 1
    fator.current = passoFoco(fator.current, alvo, dt)
    const opacidade = fator.current * suave(curso.valor)
    if (opacidade === 1 && aplicada.current === 1) return
    aplicada.current = opacidade
    if (grupo.current) grupo.current.visible = opacidade > 0
    aplicar(grupo.current, opacidade, alvo < 1 || opacidade < 1)
  })
}
