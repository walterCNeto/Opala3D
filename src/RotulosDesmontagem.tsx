/** Números dos itens do manual (ou o nome curto) flutuando ao lado de cada peça do conjunto em vista explodida. */
import { useRef } from 'react'
import { Html } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import type { Group } from 'three'
import { pecas, type Peca } from './data'
import { MM } from './scene'
import { CONJUNTOS, itemDaPeca } from './transmissao'
import { useTransmissao } from './useTransmissao'
import { ehRoda, rotuloDaPeca } from './freios'
import { ehAux, rotuloAux } from './auxiliares'

function Rotulo({ p, d }: { p: Peca; d: [number, number, number] }) {
  const g = useRef<Group>(null)
  // número do item do manual; sem ele, o rótulo curto de data/freios.json ou auxiliares.json.
  // Nos auxiliares o corpo reúne itens de várias figuras: o rótulo curto vem primeiro
  const aux = useTransmissao((s) => ehAux(s.desmontado))
  const item = ehRoda(p.id) ? undefined : aux ? (rotuloAux(p.id) ?? itemDaPeca(p)) : (itemDaPeca(p) ?? rotuloDaPeca(p.id) ?? (p.rotulo ? Number(p.rotulo) : undefined))
  const centro = p.geo.envelope?.centro ?? [0, 0, 0]
  useFrame(() => {
    const t = useTransmissao.getState().desmontagem
    g.current?.position.set(
      (p.geo.pos[0] + centro[0] + d[0] * t) * MM,
      (p.geo.pos[1] + centro[1] + d[1] * t) * MM,
      (p.geo.pos[2] + centro[2] + d[2] * t) * MM,
    )
    if (g.current) g.current.visible = t > 0.05
  })
  if (item === undefined) return null
  return (
    <group ref={g} visible={false}>
      <Html center zIndexRange={[20, 0]} style={{ pointerEvents: 'none' }}>
        <span className="rotulo-item" title={p.nome}>
          {item}
        </span>
      </Html>
    </group>
  )
}

export function RotulosDesmontagem() {
  const c = useTransmissao((s) => s.desmontado)
  if (!c) return null
  return (
    <>
      {Object.entries(CONJUNTOS[c].deslocamento).map(([id, d]) => {
        const p = pecas.find((x) => x.id === id)
        return p ? <Rotulo key={id} p={p} d={d} /> : null
      })}
    </>
  )
}
