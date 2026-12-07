/** Peça do acabamento externo gerada no navegador (lote 18): vidros, borrachas, frisos, lanternas, para-choques… */
import { useEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Color, DoubleSide, MeshStandardMaterial, type Group, type Material } from 'three'
import { geometriasDe, useDadosAcabamento } from './acabamento'
import type { NomeMaterial } from './acabamento_geom'
import type { Peca } from './data'
import { clonarMaterial, tamanhoGeo, useAparencia, usePrecompilar, type Proprio } from './Part'
import { MM } from './scene'
import { useStore } from './store'
import { alvoDoVidro, passoVidro, useVidros } from './useVidros'

type Receita = { cor: string; metal?: number; rug?: number; opac?: number; emissivo?: string; brilha?: boolean }

/** Aparência de cada material; só os que acendem (lâmpada e lentes) deixam o modo Circuitos mexer no brilho. */
const RECEITAS: Record<NomeMaterial, Receita> = {
  vidro: { cor: '#9fc6b4', metal: 0, rug: 0.04, opac: 0.3 },
  borracha: { cor: '#151515', rug: 0.92 },
  cromo: { cor: '#dfe3e6', metal: 1, rug: 0.14 },
  pintura: { cor: '#0d0d10', metal: 0.6, rug: 0.25 },
  cinza: { cor: '#8b9096', metal: 0.25, rug: 0.5 },
  plastico: { cor: '#1c1d1f', rug: 0.6 },
  metal: { cor: '#9aa0a6', metal: 0.85, rug: 0.4 },
  refletor: { cor: '#cdd1d5', metal: 1, rug: 0.08 },
  lente_clara: { cor: '#e9f3f9', metal: 0, rug: 0.05, opac: 0.4, brilha: true },
  lente_ambar: { cor: '#ff9a1a', metal: 0, rug: 0.1, opac: 0.8, brilha: true },
  lente_vermelha: { cor: '#c01212', metal: 0, rug: 0.1, opac: 0.82, brilha: true },
  lente_branca: { cor: '#f3f3f3', metal: 0, rug: 0.1, opac: 0.7, brilha: true },
  lampada: { cor: '#fff1b8', metal: 0, rug: 0.3, emissivo: '#000000', brilha: true },
}

const modelos = new Map<NomeMaterial, MeshStandardMaterial>()
function modelo(nome: NomeMaterial): MeshStandardMaterial {
  let m = modelos.get(nome)
  if (!m) {
    const r = RECEITAS[nome]
    m = new MeshStandardMaterial({
      color: new Color(r.cor),
      metalness: r.metal ?? 0,
      roughness: r.rug ?? 0.5,
      transparent: r.opac !== undefined,
      opacity: r.opac ?? 1,
      depthWrite: r.opac === undefined,
      side: DoubleSide,
      emissive: new Color(r.emissivo ?? '#000000'),
    })
    m.userData.semBrilho = !r.brilha
    modelos.set(nome, m)
  }
  return m
}

export function ProceduralPeca({ p, selecionada }: { p: Peca; selecionada: boolean }) {
  const dados = useDadosAcabamento()
  const espelho = p.espelhar !== false && p.id.endsWith('_d')
  const partes = useMemo(() => (dados && p.forma ? geometriasDe(dados, p.forma, espelho) : []), [dados, p.forma, espelho])
  // um material próprio por peça (o corte e o raio-X mexem nele; o brilho do modo Circuitos também)
  const proprios = useMemo<Proprio[]>(() => partes.map((x) => clonarMaterial(modelo(x.material))), [partes])
  const { planos } = useAparencia(proprios, false)
  const ref = usePrecompilar(proprios)

  const curso = useMemo(() => {
    const c = dados?.formas[p.forma!]?.curso
    return c ? ([c[0], c[1], espelho ? -c[2] : c[2]] as const) : undefined
  }, [dados, p.forma, espelho])
  const fixo = useRef<Group>(null)
  const movel = useRef<Group>(null)
  const nivel = useRef(0)
  const porta = p.abertura
  useEffect(() => {
    // monta já no estado certo: sem repetir a animação ao religar o sistema
    if (porta && curso) nivel.current = alvoDoVidro(useVidros.getState().manual, porta, !!useStore.getState().abertas[porta])
  }, [porta, curso])
  useFrame((_, dt) => {
    if (!curso || !porta || !movel.current) return
    const alvo = alvoDoVidro(useVidros.getState().manual, porta, !!useStore.getState().abertas[porta])
    if (nivel.current === alvo) return
    nivel.current = passoVidro(nivel.current, alvo, Math.min(dt, 0.1))
    movel.current.position.set(curso[0] * MM * nivel.current, curso[1] * MM * nivel.current, curso[2] * MM * nivel.current)
  })

  const itens = partes.map((x, i) => (
    <mesh key={i} geometry={x.geometria} material={proprios[i].material as Material} userData={{ grupo: x.grupo }} />
  ))
  return (
    <group ref={ref}>
      <group ref={fixo}>{partes.map((x, i) => x.grupo === 'fixo' && itens[i])}</group>
      <group ref={movel}>{partes.map((x, i) => x.grupo !== 'fixo' && itens[i])}</group>
      {selecionada && (
        <mesh position={[p.geo.pos[0] * MM, p.geo.pos[1] * MM, p.geo.pos[2] * MM]}>
          <boxGeometry args={tamanhoGeo(p.geo)} />
          <meshBasicMaterial color="#ffb000" wireframe clippingPlanes={planos} />
        </mesh>
      )}
    </group>
  )
}
