import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import type { Group } from 'three'
import { anguloDe, chao, passoAbertura, type Abertura } from './aberturas'
import { useStore } from './store'

/** Ref do grupo da abertura (na origem da dobradiça), girado rumo ao estado do store. */
export function useDobradica(a: Abertura) {
  const grupo = useRef<Group>(null)
  // quem monta já aberto (troca de carroceria, sistema religado) não repete a animação
  const fracao = useRef(useStore.getState().abertas[a.id] ? 1 : 0)
  useFrame((_, dt) => {
    const g = grupo.current
    if (!g) return
    fracao.current = passoAbertura(fracao.current, !!useStore.getState().abertas[a.id], Math.min(dt, 0.1))
    g.rotation[a.eixo] = anguloDe(a, fracao.current, chao.valor)
  })
  return grupo
}
