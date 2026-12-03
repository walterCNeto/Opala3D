/** Estado do volante e dos cursos, e a aplicação das poses do chassi no 3D. */
import { useEffect, useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { BufferAttribute, Matrix4, Vector3, type Group, type Mesh } from 'three'
import { create } from 'zustand'
import {
  CURSO_MAX,
  CURSO_MIN,
  DURACAO_LOMBADA,
  SEM_CURSO,
  VOLANTE_MAX,
  cursosEfetivos,
  limitar,
  posesChassi,
  subidaDaBarra,
  type Canto,
  type Cursos,
} from './chassi'
import { MM } from './scene'

type Estado = {
  /** graus; positivo = horário (vira à direita) */
  volante: number
  /** curso de cada roda nos controles (mm) */
  cursos: Cursos
  /** performance.now() do começo da lombada */
  lombada: number | null
  setVolante: (v: number) => void
  setCurso: (c: Canto, v: number) => void
  passarLombada: () => void
  zerar: () => void
}

export const useChassi = create<Estado>((set) => ({
  volante: 0,
  cursos: SEM_CURSO,
  lombada: null,
  setVolante: (v) => set({ volante: limitar(v, -VOLANTE_MAX, VOLANTE_MAX) }),
  setCurso: (c, v) => set((s) => ({ cursos: { ...s.cursos, [c]: limitar(v, CURSO_MIN, CURSO_MAX) } })),
  passarLombada: () => set({ lombada: performance.now() }),
  zerar: () => set({ volante: 0, cursos: SEM_CURSO, lombada: null }),
}))

/** Cursos neste instante, com a lombada em andamento. */
function cursosAgora(): Cursos {
  const { cursos, lombada } = useChassi.getState()
  if (lombada === null) return cursos
  const t = (performance.now() - lombada) / 1000
  if (t < DURACAO_LOMBADA) return cursosEfetivos(cursos, t)
  useChassi.setState({ lombada: null })
  return cursos
}

let cache = { chave: '', poses: new Map<string, Matrix4>(), cursos: SEM_CURSO }

/** Poses do quadro, calculadas uma vez para todas as peças; translações já em metros. */
export function quadroDoChassi() {
  const cursos = cursosAgora()
  const { volante } = useChassi.getState()
  const chave = [volante, cursos.de, cursos.dd, cursos.te, cursos.td].map((v) => v.toFixed(2)).join()
  if (chave !== cache.chave) {
    const poses = posesChassi(volante, cursos)
    // várias peças dividem a mesma matriz (ponta de eixo, eixo traseiro): converter uma vez só
    for (const m of new Set(poses.values())) {
      m.elements[12] *= MM
      m.elements[13] *= MM
      m.elements[14] *= MM
    }
    cache = { chave, poses, cursos }
  }
  return cache
}

/** Leva o grupo da peça (no referencial do carro) à pose do chassi; sem pose, devolve ao lugar. */
export function usePoseChassi(id: string, grupo: RefObject<Group | null>) {
  const aplicado = useRef<Group | null>(null)
  useFrame(() => {
    const g = grupo.current
    if (!g) return
    const m = quadroDoChassi().poses.get(id)
    if (m) {
      g.matrixAutoUpdate = false
      g.matrix.copy(m)
      g.matrixWorldNeedsUpdate = true
      aplicado.current = g
    } else if (aplicado.current === g) {
      g.matrix.identity()
      g.matrixAutoUpdate = true
      g.matrixWorldNeedsUpdate = true
      aplicado.current = null
    }
  })
}

type Original = { malha: Mesh; paraCarro: Matrix4; pontos: Float32Array; geometria: Mesh['geometry'] }

/**
 * A barra estabilizadora dianteira torce: cada vértice sobe conforme a distância aos mancais. A
 * geometria é trocada por uma cópia em ponto flutuante na primeira vez que alguma roda se mexe.
 */
export function useBarraTorcida(id: string, grupo: RefObject<Group | null>) {
  const estado = useRef<{ originais: Original[]; chave: string } | null>(null)
  useEffect(
    () => () => {
      for (const o of estado.current?.originais ?? []) {
        o.malha.geometry.dispose()
        o.malha.geometry = o.geometria
      }
      estado.current = null
    },
    [],
  )
  useFrame(() => {
    const g = grupo.current
    if (id !== 'barra_estab_diant' || !g) return
    const { cursos } = quadroDoChassi()
    const chave = `${cursos.de.toFixed(1)},${cursos.dd.toFixed(1)}`
    if (!estado.current && !cursos.de && !cursos.dd) return
    if (estado.current?.chave === chave) return
    if (!estado.current) {
      const originais: Original[] = []
      g.updateWorldMatrix(true, true)
      const inverso = g.matrixWorld.clone().invert()
      g.traverse((o) => {
        const malha = o as Mesh
        // o contorno de seleção é filho de outra malha e usa a geometria dela
        if (!malha.isMesh || (malha.parent as Mesh).isMesh) return
        const paraCarro = inverso.clone().multiply(malha.matrixWorld)
        const geometria = malha.geometry
        const pos = geometria.getAttribute('position')
        const pontos = new Float32Array(pos.count * 3)
        const v = new Vector3()
        for (let i = 0; i < pos.count; i++) v.fromBufferAttribute(pos, i).applyMatrix4(paraCarro).toArray(pontos, i * 3)
        const copia = geometria.clone()
        copia.setAttribute('position', new BufferAttribute(new Float32Array(pos.count * 3), 3))
        malha.geometry = copia
        originais.push({ malha, paraCarro, pontos, geometria })
      })
      if (!originais.length) return
      estado.current = { originais, chave: '' }
    }
    estado.current.chave = chave
    for (const { malha, paraCarro, pontos } of estado.current.originais) {
      const paraMalha = paraCarro.clone().invert()
      const pos = malha.geometry.getAttribute('position') as BufferAttribute
      const v = new Vector3()
      for (let i = 0; i < pos.count; i++) {
        v.fromArray(pontos, i * 3)
        v.y += subidaDaBarra(v.x / MM, v.z / MM, cursos) * MM
        v.applyMatrix4(paraMalha)
        pos.setXYZ(i, v.x, v.y, v.z)
      }
      pos.needsUpdate = true
      malha.geometry.computeBoundingBox()
      malha.geometry.computeBoundingSphere()
    }
  })
}
