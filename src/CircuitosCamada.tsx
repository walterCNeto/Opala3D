/**
 * Parte 3D do modo "Circuitos", carregada sob demanda: acende componentes, fusíveis e lâmpadas, anima
 * a corrente pelos fios e desenha os fachos e o som da buzina. Vai dentro do grupo do carro.
 */
import { useEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import { AdditiveBlending, DoubleSide, Matrix4, type Group, type InstancedMesh } from 'three'
import chicote from '../data/chicote.json'
import {
  circuitoPorId,
  componentesAtivos,
  componentesDe,
  comprimento,
  energizado,
  fusiveisAtivos,
  intermitente,
  ordenarCorrente,
  pecasDoCircuito,
  pontoEm,
  type Estado,
  type Fio,
} from './circuitos'
import { pecas } from './data'
import { MM } from './scene'
import { useBrilho, type Brilho } from './useBrilho'
import { useCircuitos } from './useCircuitos'

export const fios = chicote.fios as Fio[]
export const legenda = chicote.legenda as Record<string, { cor: string; massa?: boolean }>

const PISCADAS = 1.5 // por segundo
const VELOCIDADE = 420 // mm/s
const PASSO = 110 // mm entre dois pontos de corrente
const RAIO = 8 * MM
const MAXIMO = 1200

const COR_LAMPADA: [RegExp, string, number][] = [
  [/^farol_re_/, '#ffffff', 1.4],
  [/^farol_/, '#fff3c4', 1.8],
  [/^farolete_/, '#ffa21f', 1.4],
  [/^lanterna_tras_/, '#ff1a0f', 1.5],
  [/^luz_/, '#fff0c8', 1.5],
]

/** O que acende e como: os componentes do circuito de leve, os energizados forte. */
function brilhos(id: string, doCircuito: Fio[], e: Estado) {
  const c = circuitoPorId.get(id)!
  const alvos = new Map<string, Brilho>()
  for (const p of componentesDe(c)) alvos.set(p, { cor: '#2f9be0', forca: 0.18 })
  const ativos = componentesAtivos(doCircuito, e)
  const piscam = new Set(doCircuito.filter((f) => energizado(f, e) && intermitente(f)).map((f) => f.para))
  for (const p of ativos) {
    const lampada = COR_LAMPADA.find(([r]) => r.test(p))
    const pisca = piscam.has(p) ? PISCADAS : undefined
    alvos.set(p, lampada ? { cor: lampada[1], forca: lampada[2], pisca } : { cor: '#ffb000', forca: 0.55, pisca })
  }
  // a caixa fica de leve; quem pisca é o fusível com corrente
  if (alvos.has('caixa_fusiveis')) alvos.set('caixa_fusiveis', { cor: '#2f9be0', forca: 0.12 })
  for (const n of c.fusiveis ?? []) alvos.set(`fusivel_${n}`, { cor: '#5b6b75', forca: 0.5 })
  for (const n of fusiveisAtivos(doCircuito, e)) alvos.set(`fusivel_${n}`, { cor: '#ffe14d', forca: 2.2, pisca: 2.5 })
  // fusível queimado: a lâmina fica vermelha e fixa; o filete derretido aparece na peça marca_fusivel_N
  for (const n of c.fusiveis ?? []) {
    const queimado = !!e.queimados?.includes(n)
    alvos.set(`marca_fusivel_${n}`, queimado ? { cor: '#ff2a1a', forca: 1.8 } : { cor: '#5b6b75', forca: 0.3 })
    if (queimado) alvos.set(`fusivel_${n}`, { cor: '#ff2a1a', forca: 1.8 })
  }
  for (const p of pecasDoCircuito(c)) if (!alvos.has(p)) alvos.set(p, { forca: 0.45 })
  return alvos
}

/** Pontos de luz que andam pelos fios no sentido da fonte para a massa. */
function Corrente({ doCircuito, estado }: { doCircuito: Fio[]; estado: Estado }) {
  const malha = useRef<InstancedMesh>(null)
  const caminho = useMemo(
    () => ordenarCorrente(doCircuito.filter((f) => energizado(f, estado))).map((f) => ({ ...f, l: comprimento(f.pontos) })),
    [doCircuito, estado],
  )
  const m = useMemo(() => new Matrix4(), [])

  useFrame(() => {
    const alvo = malha.current
    if (!alvo) return
    const t = performance.now() / 1000
    const aceso = (t * PISCADAS) % 1 < 0.5
    let n = 0
    for (const f of caminho) {
      if (intermitente(f) && !aceso) continue
      // a fase vem da distância até a fonte: os pontos passam de um fio ao seguinte sem salto
      for (let d = (((t * VELOCIDADE - f.inicio) % PASSO) + PASSO) % PASSO; d < f.l && n < MAXIMO; d += PASSO) {
        const [x, y, z] = pontoEm(f.pontos, d)
        alvo.setMatrixAt(n++, m.makeTranslation(x * MM, y * MM, z * MM))
      }
    }
    alvo.count = n
    alvo.instanceMatrix.needsUpdate = true
  })

  return (
    <instancedMesh ref={malha} args={[undefined, undefined, MAXIMO]} frustumCulled={false} renderOrder={20} raycast={() => null}>
      <sphereGeometry args={[RAIO, 10, 8]} />
      {/* por cima de tudo: a corrente aparece mesmo dentro das peças */}
      <meshBasicMaterial color="#fff27a" depthTest={false} transparent toneMapped={false} />
    </instancedMesh>
  )
}

const posDe = (id: string) => pecas.find((p) => p.id === id)!.geo.pos.map((v) => v * MM) as [number, number, number]

/** Facho do farol: um cone aditivo à frente; a luz baixa aponta para o chão e alcança menos. */
function Facho({ id, alta }: { id: string; alta: boolean }) {
  const [x, y, z] = posDe(id)
  const alcance = alta ? 3.2 : 1.9
  return (
    <group position={[x + 0.02, y, z]} rotation={[0, 0, alta ? 0 : -0.16]}>
      <mesh position={[alcance / 2, 0, 0]} rotation={[0, 0, Math.PI / 2]} raycast={() => null}>
        <coneGeometry args={[alta ? 0.42 : 0.5, alcance, 28, 1, true]} />
        <meshBasicMaterial color="#fff1b8" transparent opacity={0.13} blending={AdditiveBlending} depthWrite={false} side={DoubleSide} />
      </mesh>
      <mesh rotation={[0, Math.PI / 2, 0]} position={[0.015, 0, 0]} raycast={() => null}>
        <planeGeometry args={[0.27, 0.11]} />
        <meshBasicMaterial color="#fffbe6" toneMapped={false} side={DoubleSide} />
      </mesh>
    </group>
  )
}

/** Anéis de som saindo da buzina. */
function Som({ id }: { id: string }) {
  const aneis = useRef<Group>(null)
  useFrame(() => {
    aneis.current?.children.forEach((o, k) => {
      const f = (performance.now() / 700 + k / 3) % 1
      o.position.x = 0.04 + f * 0.35
      o.scale.setScalar(0.5 + f * 1.6)
      ;((o as unknown as { material: { opacity: number } }).material).opacity = 0.8 * (1 - f)
    })
  })
  return (
    <group position={posDe(id)}>
      <group ref={aneis}>
        {[0, 1, 2].map((k) => (
          <mesh key={k} rotation={[0, Math.PI / 2, 0]} renderOrder={19} raycast={() => null}>
            <torusGeometry args={[0.075, 0.006, 8, 32]} />
            <meshBasicMaterial color="#56ccf2" transparent depthTest={false} toneMapped={false} />
          </mesh>
        ))}
      </group>
      <Html center position={[0.15, 0.2, 0]} style={{ fontSize: 28, pointerEvents: 'none' }}>
        <span role="img" aria-label="buzina soando">🔊</span>
      </Html>
    </group>
  )
}

export function CircuitosCamada() {
  const id = useCircuitos((s) => s.circuito)
  const estado = useCircuitos((s) => s.estado)
  const doCircuito = useMemo(() => fios.filter((f) => f.circuito === id), [id])

  useEffect(() => {
    useBrilho.setState({ alvos: id ? brilhos(id, doCircuito, estado) : new Map() })
    return () => useBrilho.setState({ alvos: new Map() })
  }, [id, doCircuito, estado])

  if (!id) return null
  const ativos = componentesAtivos(doCircuito, estado)
  return (
    <group>
      <Corrente doCircuito={doCircuito} estado={estado} />
      {['farol_e', 'farol_d'].map((f) => ativos.has(f) && <Facho key={f} id={f} alta={estado.alta} />)}
      {['buzina_e', 'buzina_d'].map((b) => ativos.has(b) && <Som key={b} id={b} />)}
    </group>
  )
}
