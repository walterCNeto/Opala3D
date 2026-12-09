/** Peça do acabamento externo gerada no navegador (lote 18): vidros, borrachas, frisos, lanternas, para-choques… */
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Color, DoubleSide, MeshStandardMaterial, type Group, type Material } from 'three'
import { geometriasDe, useDadosAcabamento } from './acabamento'
import type { NomeMaterial } from './acabamento_geom'
import { cores_fio as coresFio } from '../data/eletrica21_cfg.json'
import type { Peca } from './data'
import { valorFonte } from './interior'
import { animDoLado, matrizDoGrupo } from './interior_transf'
import { clonarMaterial, tamanhoGeo, useAparencia, usePrecompilar, type Proprio } from './Part'
import { MM } from './scene'
import { quadro } from './useInterior'
import { niveisVidro } from './useVidros'

type Receita = { cor: string; metal?: number; rug?: number; opac?: number; emissivo?: string; brilha?: boolean }

/** Aparência de cada material; só os que acendem (lâmpada e lentes) deixam o modo Circuitos mexer no brilho. */
const RECEITAS: Record<Exclude<NomeMaterial, `fio_${string}`>, Receita> = {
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
  // interior (lote 19)
  tecido: { cor: '#3b3e44', rug: 0.95 },
  vinil: { cor: '#222427', rug: 0.7 },
  carpete: { cor: '#2a2b2e', rug: 1 },
  forro: { cor: '#8d8b86', rug: 0.95 },
  cinto: { cor: '#17181a', rug: 0.9 },
  mostrador: { cor: '#0b0c0d', rug: 0.5 },
  ponteiro: { cor: '#ff7a1a', rug: 0.4, emissivo: '#000000' },
  marca: { cor: '#e8e6df', rug: 0.5, emissivo: '#000000' },
  lente_verde: { cor: '#1f8f3a', metal: 0, rug: 0.1, opac: 0.85, emissivo: '#000000', brilha: true },
  lente_azul: { cor: '#2a55d8', metal: 0, rug: 0.1, opac: 0.85, emissivo: '#000000', brilha: true },
  // mecânica (lote 20)
  aluminio: { cor: '#b9bec4', metal: 0.9, rug: 0.35 },
  ferro: { cor: '#4b4e53', metal: 0.7, rug: 0.55 },
  latao: { cor: '#c4a04a', metal: 0.85, rug: 0.3 },
  translucido: { cor: '#e6dfc4', metal: 0, rug: 0.3, opac: 0.55 },
  // elétrica (lote 21)
  etiqueta: { cor: '#ece9e0', rug: 0.6 },
  filete: { cor: '#d6d8da', metal: 0.8, rug: 0.3 },
  carbonizado: { cor: '#060606', rug: 0.9 },
  conector: { cor: '#2a2c30', rug: 0.55 },
  rele: { cor: '#33363b', rug: 0.5 },
  agua: { cor: '#4aa3d6', metal: 0, rug: 0.1, opac: 0.6 },
}
/** Fios (lote 21): a cor do código no data/eletrica21_cfg.json. */
const receitaDe = (nome: NomeMaterial): Receita =>
  nome.startsWith('fio_') ? { cor: (coresFio as Record<string, string>)[nome] ?? '#888888', rug: 0.55 } : RECEITAS[nome as keyof typeof RECEITAS]

const modelos = new Map<NomeMaterial, MeshStandardMaterial>()
function modelo(nome: NomeMaterial): MeshStandardMaterial {
  let m = modelos.get(nome)
  if (!m) {
    const r = receitaDe(nome)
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
  // animações por grupo (interior, lote 19): ponteiros, banco, manivela, porta-luvas, luzes-espia
  const anim = useMemo(() => animDoLado(dados?.formas[p.forma!]?.anim, espelho), [dados, p.forma, espelho])
  const animados = useMemo(() => (anim ? [...new Set(partes.map((x) => x.grupo))].filter((g) => g in anim) : []), [anim, partes])
  const grupos = useRef(new Map<string, Group>())
  const fixo = useRef<Group>(null)
  const movel = useRef<Group>(null)
  const porta = p.abertura
  useFrame(() => {
    if (curso && porta && movel.current) {
      const n = niveisVidro[porta] ?? 0
      movel.current.position.set(curso[0] * MM * n, curso[1] * MM * n, curso[2] * MM * n)
    }
    if (!anim || !animados.length) return
    const valor = (f: string) => valorFonte(f, quadro.ctx)
    for (const g of animados) {
      const a = anim[g]
      const no = grupos.current.get(g)
      if (a.transf && no) {
        no.matrix.copy(matrizDoGrupo(a.transf, valor))
        no.matrixWorldNeedsUpdate = true
      }
      if (a.luz) {
        const aceso = valor(a.luz.fonte) > 0.5
        partes.forEach((x, i) => {
          if (x.grupo !== g) return
          const m = proprios[i].material as MeshStandardMaterial
          m.emissive.set(aceso ? a.luz!.cor : '#000000')
          m.emissiveIntensity = aceso ? (a.luz!.forca ?? 1.6) : 0
        })
      }
    }
  })

  const itens = partes.map((x, i) => (
    <mesh key={i} geometry={x.geometria} material={proprios[i].material as Material} userData={{ grupo: x.grupo }} />
  ))
  const doGrupo = (g: string) => partes.map((x, i) => x.grupo === g && itens[i])
  return (
    <group ref={ref}>
      <group ref={fixo}>{partes.map((x, i) => x.grupo === 'fixo' && itens[i])}</group>
      <group ref={movel}>{partes.map((x, i) => x.grupo !== 'fixo' && !animados.includes(x.grupo) && itens[i])}</group>
      {animados.map((g) => (
        <group
          key={g}
          matrixAutoUpdate={false}
          ref={(no) => {
            if (no) grupos.current.set(g, no)
            else grupos.current.delete(g)
          }}
        >
          {doGrupo(g)}
        </group>
      ))}
      {selecionada && (
        <mesh position={[p.geo.pos[0] * MM, p.geo.pos[1] * MM, p.geo.pos[2] * MM]}>
          <boxGeometry args={tamanhoGeo(p.geo)} />
          <meshBasicMaterial color="#ffb000" wireframe clippingPlanes={planos} />
        </mesh>
      )}
    </group>
  )
}
