import { forwardRef, useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import { Color, DoubleSide, Euler, InstancedMesh, Matrix4, MeshStandardMaterial, Quaternion, Vector3, type Group, type Object3D } from 'three'
import { planoDeCorte } from './corte'
import { type Peca } from './data'
import { idsEmFoco } from './foco'
import {
  AFASTAMENTO_EXTRA,
  COR_ACABAMENTO,
  COR_SELECIONADO,
  GRUPOS_FIXADOR,
  fatorDeAfastamento,
  geometriaFixador,
  matrizDoPonto,
  type GrupoFixador,
} from './fixadores'
import { MM, useClipping } from './scene'
import { useStore } from './store'
import { useFixadores } from './useFixadores'
import { useMontagem } from './useMontagem'
import { useQuiz } from './useQuiz'

const RAD = Math.PI / 180
/** Pixels que o ponteiro pode andar e o gesto ainda contar como clique. */
const ARRASTO_MAX = 5

/** Quadro (referencial do carro, já com a explosão e a pose) de cada peça com fixadores que está na cena. */
const quadros = new Map<string, Object3D>()

/**
 * Grupo que as peças com fixadores levam dentro do próprio grupo (depois do explodir, da desmontagem e do
 * movimento): ali o referencial é o do carro, em metros, e os fixadores o seguem.
 */
export function QuadroFixadores({ p, base, node }: { p: Peca; base: Vector3; node: boolean }) {
  const id = p.id
  // peça sem glb_transform "node": o grupo de fora já leva o giro de geo; o quadro o desfaz
  const giro = useMemo(() => {
    const r = p.geo.rot ?? [0, 0, 0]
    return new Quaternion().setFromEuler(new Euler(r[0] * RAD, r[1] * RAD, r[2] * RAD)).invert()
  }, [p.geo.rot])
  const ref = useRef<Group>(null)
  useEffect(() => {
    const g = ref.current
    if (!g) return
    quadros.set(id, g)
    return () => void quadros.delete(id)
  }, [id])
  if (!p.pontos_fixacao?.length) return null
  return node ? <group ref={ref} position={base} /> : <group ref={ref} quaternion={giro} />
}

const NADA = new Matrix4().makeScale(0, 0, 0)

type Quadro = { m: Matrix4; fator: number }

/**
 * Todos os fixadores: um InstancedMesh por tipo e medida. Cada quadro lê o quadro de cada peça (que se mexe com
 * o explodir, a desmontagem e o motor) e recompõe as matrizes; o fixador de uma peça que não está na cena (sistema
 * escondido, fora do foco) some.
 */
export function Fixadores() {
  const esconder = useFixadores((s) => s.esconder)
  const planos = useClipping()
  const raiz = useRef<Group>(null)
  const malhas = useRef<(InstancedMesh | null)[]>([])
  const material = useMemo(() => new MeshStandardMaterial({ color: '#ffffff', metalness: 0.8, roughness: 0.4, side: DoubleSide }), [])
  const locais = useMemo(() => GRUPOS_FIXADOR.map((g) => g.entradas.map((e) => matrizDoPonto(e.ponto))), [])
  const selecionado = useFixadores((s) => s.selecionado)
  const aplicadaCor = useRef<{ malha: InstancedMesh; i: number } | undefined>(undefined)

  useLayoutEffect(() => {
    material.clippingPlanes = planos
    material.needsUpdate = true
  }, [material, planos])

  // a cor de cada instância: o acabamento; o fixador escolhido fica âmbar
  useEffect(() => {
    GRUPOS_FIXADOR.forEach((g, k) => {
      const malha = malhas.current[k]
      if (!malha) return
      g.entradas.forEach((e, i) => malha.setColorAt(i, new Color(COR_ACABAMENTO[e.ponto.acabamento ?? 'zincado'])))
      if (malha.instanceColor) malha.instanceColor.needsUpdate = true
    })
  }, [esconder])
  useEffect(() => {
    const antes = aplicadaCor.current
    if (antes?.malha.instanceColor) {
      const e = GRUPOS_FIXADOR[malhas.current.indexOf(antes.malha)]?.entradas[antes.i]
      if (e) antes.malha.setColorAt(antes.i, new Color(COR_ACABAMENTO[e.ponto.acabamento ?? 'zincado']))
      antes.malha.instanceColor.needsUpdate = true
    }
    aplicadaCor.current = undefined
    if (!selecionado) return
    GRUPOS_FIXADOR.forEach((g, k) => {
      const i = g.entradas.findIndex((e) => e.peca.id === selecionado.peca && e.indice === selecionado.indice)
      const malha = malhas.current[k]
      if (i < 0 || !malha) return
      malha.setColorAt(i, new Color(COR_SELECIONADO))
      if (malha.instanceColor) malha.instanceColor.needsUpdate = true
      aplicadaCor.current = { malha, i }
    })
  }, [selecionado, esconder])

  const temp = useMemo(() => ({ m: new Matrix4(), l: new Matrix4(), inv: new Matrix4(), v: new Vector3(), quadros: new Map<string, Quadro>(), pool: [] as Quadro[] }), [])
  useFrame(() => {
    const r = raiz.current
    if (!r || esconder) return
    r.updateWorldMatrix(true, false)
    temp.inv.copy(r.matrixWorld).invert()
    // o quadro de cada peça no referencial do carro, e o quanto ela saiu do lugar
    const { isolado, destaque, focoSolto } = useStore.getState()
    const foco = idsEmFoco(isolado, destaque, performance.now(), focoSolto)
    temp.quadros.clear()
    let usados = 0
    for (const [id, o] of quadros) {
      if (foco && !foco.includes(id)) continue
      o.updateWorldMatrix(true, false)
      const q = (temp.pool[usados] ??= { m: new Matrix4(), fator: 0 })
      usados++
      q.m.multiplyMatrices(temp.inv, o.matrixWorld)
      temp.quadros.set(id, q)
    }
    GRUPOS_FIXADOR.forEach((g, k) => {
      const malha = malhas.current[k]
      if (!malha) return
      g.entradas.forEach((e, i) => {
        const q = temp.quadros.get(e.peca.id)
        if (!q) return malha.setMatrixAt(i, NADA)
        // quanto a peça saiu do lugar (m): explodir, desmontagem e "solta" da montagem
        const el = q.m.elements
        const desloc = Math.hypot(el[12] - e.peca.geo.pos[0] * MM, el[13] - e.peca.geo.pos[1] * MM, el[14] - e.peca.geo.pos[2] * MM)
        const extra = AFASTAMENTO_EXTRA * fatorDeAfastamento(desloc)
        temp.l.copy(locais[k][i])
        if (extra) {
          const n = e.ponto.normal
          temp.l.elements[12] += n[0] * extra
          temp.l.elements[13] += n[1] * extra
          temp.l.elements[14] += n[2] * extra
        }
        malha.setMatrixAt(i, temp.m.multiplyMatrices(q.m, temp.l))
      })
      malha.instanceMatrix.needsUpdate = true
      // a esfera de colisão do raycast vale só até a próxima matriz
      malha.boundingSphere = null
    })
  })

  if (esconder) return null
  return (
    <group ref={raiz}>
      {GRUPOS_FIXADOR.map((g, k) => (
        <Instancias key={g.chave} g={g} material={material} ref={(m) => void (malhas.current[k] = m)} />
      ))}
    </group>
  )
}

const Instancias = forwardRef<InstancedMesh, { g: GrupoFixador; material: MeshStandardMaterial }>(function Instancias({ g, material }, ref) {
  const geometria = useMemo(() => geometriaFixador(g.tipo, g.rosca, g.comprimento), [g])
  const clique = (e: ThreeEvent<MouseEvent>) => {
    const entrada = e.instanceId === undefined ? undefined : g.entradas[e.instanceId]
    if (!entrada) return
    // o que o corte removeu não captura o clique: o evento segue para a peça de trás
    const { corteAtivo, corteX, corteEixo } = useStore.getState()
    if (corteAtivo && planoDeCorte(corteX, corteEixo).distanceToPoint(e.point) < 0) return
    e.stopPropagation()
    if (useMontagem.getState().fase !== 'fechado' || e.delta > ARRASTO_MAX) return
    const quiz = useQuiz.getState()
    // no quiz o fixador responde pela peça que ele prende
    if (quiz.fase !== 'fechado') quiz.clicar(entrada.peca.id)
    else useFixadores.getState().selecionar({ peca: entrada.peca.id, indice: entrada.indice })
  }
  return <instancedMesh ref={ref} args={[geometria, material, g.entradas.length]} frustumCulled={false} onClick={clique} name={`fixadores:${g.chave}`} />
})
