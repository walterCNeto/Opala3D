/**
 * Camada 3D das linhas: o tubo de cada linha (TubeGeometry pela curva suave), conectores e abraçadeiras, as presilhas
 * (instâncias do 16b), os componentes de linha que o parts.json ainda não tem e o fluxo animado (faixas que andam
 * pelo tubo, no ritmo do estado de cada modo). Vai dentro do grupo do carro.
 */
import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import {
  CanvasTexture,
  Color,
  DoubleSide,
  Euler,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  RepeatWrapping,
  SRGBColorSpace,
  type BufferGeometry,
  type Group,
  type Texture,
} from 'three'
import { corDoFluido } from './freios'
import { geometriaFixador } from './fixadores'
import { geometriaDoTerminal } from './terminais'
import {
  SISTEMAS_LINHA,
  componentes,
  fluxoDaLinha,
  geometriaDosConectores,
  geometriaDasBocas,
  geometriaDoTubo,
  linhas,
  presilhasDe,
  terminaisDe,
  type Linha,
} from './linhas'
import { MM, useClipping } from './scene'
import { useStore } from './store'
import { quadroDoChassi } from './useChassi'
import { andarTemperatura, lerEstadoFluxo, useLinhas } from './useLinhas'

const RAD = Math.PI / 180
/** mm de tubo por faixa de fluido */
const PASSO_FAIXA = 70
const COR_FLUIDO = Object.fromEntries(SISTEMAS_LINHA.map((s) => [s.id, s.fluido]))

/** Faixas brilhantes sobre fundo preto: o emissiveMap que anda pelo tubo. */
function criarFaixas(): Texture {
  const c = document.createElement('canvas')
  c.width = 128
  c.height = 4
  const g = c.getContext('2d')!
  g.fillStyle = '#000'
  g.fillRect(0, 0, 128, 4)
  const grad = g.createLinearGradient(0, 0, 128, 0)
  grad.addColorStop(0, '#000')
  grad.addColorStop(0.45, '#fff')
  grad.addColorStop(0.7, '#aaa')
  grad.addColorStop(1, '#000')
  g.fillStyle = grad
  g.fillRect(0, 0, 128, 4)
  const t = new CanvasTexture(c)
  t.wrapS = RepeatWrapping
  t.colorSpace = SRGBColorSpace
  return t
}

const MM_PARA_METRO = (m: Matrix4) => {
  const r = m.clone()
  r.elements[12] *= 1 / MM
  r.elements[13] *= 1 / MM
  r.elements[14] *= 1 / MM
  return r
}

type Registro = {
  l: Linha
  grupo: Group
  tubo: Mesh
  conectores: Mesh | null
  bocas: Mesh | null
  material: MeshStandardMaterial
  textura: Texture
  comprimento: number
  fase: number
  chave: string
}
const registro = new Map<string, Registro>()

function LinhaMesh({ l, planos }: { l: Linha; planos: ReturnType<typeof useClipping> }) {
  const grupo = useRef<Group>(null)
  const tubo = useRef<Mesh>(null)
  const conectores = useRef<Mesh>(null)
  const bocas = useRef<Mesh>(null)
  const faixas = useMemo(() => criarFaixas(), [])
  const inicial = useMemo(() => {
    const { geometria, comprimento } = geometriaDoTubo(l)
    return { geometria, comprimento, conectores: geometriaDosConectores(l), bocas: geometriaDasBocas(l) }
  }, [l])
  const rigida = l.tipo === 'tubo_rigido'
  const material = useMemo(() => {
    const textura = faixas.clone()
    textura.needsUpdate = true
    textura.repeat.set(inicial.comprimento / PASSO_FAIXA, 1)
    return new MeshStandardMaterial({
      color: l.cor,
      roughness: rigida ? 0.35 : 0.7,
      metalness: rigida ? 0.7 : 0.05,
      emissive: new Color('#000000'),
      emissiveMap: textura,
      emissiveIntensity: 0,
      side: DoubleSide,
    })
  }, [l, faixas, inicial.comprimento, rigida])
  const metal = useMemo(() => new MeshStandardMaterial({ color: '#b9bec4', roughness: 0.4, metalness: 0.9, side: DoubleSide }), [])

  useLayoutEffect(() => {
    material.clippingPlanes = planos
    metal.clippingPlanes = planos
    material.needsUpdate = true
    metal.needsUpdate = true
  }, [material, metal, planos])
  useEffect(
    () => () => {
      material.dispose()
      metal.dispose()
    },
    [material, metal],
  )

  useLayoutEffect(() => {
    if (!grupo.current || !tubo.current) return
    registro.set(l.id, {
      l,
      grupo: grupo.current,
      tubo: tubo.current,
      conectores: conectores.current,
      bocas: bocas.current,
      material,
      textura: material.emissiveMap!,
      comprimento: inicial.comprimento,
      fase: 0,
      chave: '',
    })
    return () => void registro.delete(l.id)
  }, [l, material, inicial.comprimento])

  const clique = (e: ThreeEvent<MouseEvent>) => {
    if (e.delta > 5) return
    e.stopPropagation()
    useLinhas.getState().selecionar(l.id)
    // a linha que substitui uma peça 3D antiga continua a ser a peça dela no painel
    useStore.getState().selecionar(l.substitui ?? null)
  }
  return (
    <group ref={grupo} visible={false}>
      <mesh ref={tubo} geometry={inicial.geometria} material={material} onClick={clique} />
      {inicial.conectores && <mesh ref={conectores} geometry={inicial.conectores} material={metal} onClick={clique} />}
      {inicial.bocas && <mesh ref={bocas} geometry={inicial.bocas} material={material} onClick={clique} />}
    </group>
  )
}

/** Componentes de linha (compressor, condensador...): formas simples, com a cor do sistema. */
function Componentes({ planos }: { planos: ReturnType<typeof useClipping> }) {
  const visiveis = useLinhas((s) => s.visiveis)
  return (
    <>
      {Object.entries(componentes).map(([id, c]) => {
        const g = c.geo
        const r = g.rot ?? [0, 0, 0]
        // só aparece com alguma linha dele à vista
        const usado = linhas.some((l) => visiveis.has(l.id) && (l.origem.peca === id || l.destino.peca === id))
        return (
          <mesh
            key={id}
            visible={usado}
            name={`componente:${id}`}
            position={[g.pos[0] * MM, g.pos[1] * MM, g.pos[2] * MM]}
            rotation={new Euler(r[0] * RAD, r[1] * RAD, r[2] * RAD)}
          >
            {g.tipo === 'box' ? <boxGeometry args={g.dim!.map((v) => v * MM) as [number, number, number]} /> : <cylinderGeometry args={[g.r! * MM, g.r! * MM, g.h! * MM, 20]} />}
            <meshStandardMaterial color={c.cor} roughness={0.6} metalness={0.4} clippingPlanes={planos} transparent opacity={0.9} />
          </mesh>
        )
      })}
    </>
  )
}

/** Presilhas: um InstancedMesh por medida (o 16b), com as matrizes das posições ao longo de cada linha. */
function Presilhas({ planos }: { planos: ReturnType<typeof useClipping> }) {
  const visiveis = useLinhas((s) => s.visiveis)
  const grupos = useMemo(() => {
    const por = new Map<string, { rosca: string; d: number; entradas: { linha: string; m: Matrix4 }[] }>()
    for (const l of linhas)
      for (const p of presilhasDe(l)) {
        const chave = `${p.presilha.rosca}|${l.diametro_mm}`
        const g = por.get(chave) ?? { rosca: p.presilha.rosca, d: l.diametro_mm, entradas: [] }
        g.entradas.push({ linha: l.id, m: p.matriz })
        por.set(chave, g)
      }
    return [...por.values()]
  }, [])
  const malhas = useRef<(InstancedMesh | null)[]>([])
  const material = useMemo(() => new MeshStandardMaterial({ color: '#c4cbd0', metalness: 0.8, roughness: 0.4, side: DoubleSide }), [])
  useLayoutEffect(() => {
    material.clippingPlanes = planos
    material.needsUpdate = true
  }, [material, planos])
  useLayoutEffect(() => {
    const nada = new Matrix4().makeScale(0, 0, 0)
    grupos.forEach((g, k) => {
      const m = malhas.current[k]
      if (!m) return
      g.entradas.forEach((e, i) => m.setMatrixAt(i, visiveis.has(e.linha) ? e.m : nada))
      m.instanceMatrix.needsUpdate = true
      m.boundingSphere = null
    })
  }, [grupos, visiveis])
  return (
    <>
      {grupos.map((g, k) => (
        <instancedMesh
          key={`${g.rosca}|${g.d}`}
          ref={(m) => void (malhas.current[k] = m)}
          args={[geometriaFixador('presilha', g.rosca, g.d) as BufferGeometry, material, g.entradas.length]}
          frustumCulled={false}
          name={`presilhas-linhas:${g.rosca}:${g.d}`}
        />
      ))}
    </>
  )
}

/** Abraçadeiras e porcas das pontas: um InstancedMesh por tipo e diâmetro, como os fixadores do 16b. */
function Terminais({ planos }: { planos: ReturnType<typeof useClipping> }) {
  const grupos = useMemo(() => {
    const por = new Map<string, { tipo: 'abracadeira' | 'porca_conexao'; d: number; entradas: { l: Linha; k: number }[] }>()
    for (const l of linhas)
      (l.terminais ?? []).forEach((t, k) => {
        const chave = `${t.tipo}|${t.d}`
        const g = por.get(chave) ?? { tipo: t.tipo, d: t.d, entradas: [] }
        g.entradas.push({ l, k })
        por.set(chave, g)
      })
    return [...por.values()]
  }, [])
  const malhas = useRef<(InstancedMesh | null)[]>([])
  const material = useMemo(() => new MeshStandardMaterial({ color: '#c4cbd0', metalness: 0.85, roughness: 0.35 }), [])
  const anterior = useRef<unknown>(undefined)
  const chaveAntes = useRef('')
  useLayoutEffect(() => {
    material.clippingPlanes = planos
    material.needsUpdate = true
  }, [material, planos])
  useFrame(() => {
    const { visiveis } = useLinhas.getState()
    const { poses, chave } = quadroDoChassi()
    // só refaz quando muda o que está à vista ou a suspensão
    const agora = `${chave}|${poses.size}`
    if (anterior.current === visiveis && chaveAntes.current === agora) return
    anterior.current = visiveis
    chaveAntes.current = agora
    const nada = new Matrix4().makeScale(0, 0, 0)
    grupos.forEach((g, i) => {
      const m = malhas.current[i]
      if (!m) return
      g.entradas.forEach(({ l, k }, j) => {
        const pose = l.segue ? poses.get(l.segue) : undefined
        m.setMatrixAt(j, visiveis.has(l.id) ? terminaisDe(l, pose && MM_PARA_METRO(pose))[k].matriz : nada)
      })
      m.instanceMatrix.needsUpdate = true
      m.boundingSphere = null
    })
  })
  return (
    <>
      {grupos.map((g, i) => (
        <instancedMesh
          key={`${g.tipo}|${g.d}`}
          ref={(m) => void (malhas.current[i] = m)}
          args={[geometriaDoTerminal(g.tipo, g.d), material, g.entradas.length]}
          frustumCulled={false}
          name={`terminais-linhas:${g.tipo}:${g.d}`}
        />
      ))}
    </>
  )
}

const corTemp = new Color()

/** O laço do quadro: visibilidade, pose dos flexíveis, fluxo (cor, brilho e deslocamento das faixas). */
function Animacao() {
  useFrame((_, dt) => {
    andarTemperatura(dt)
    const { visiveis, selecionada } = useLinhas.getState()
    if (!visiveis.size) {
      for (const r of registro.values()) r.grupo.visible = false
      return
    }
    const estado = lerEstadoFluxo()
    const { poses, chave: chaveChassi } = quadroDoChassi()
    for (const r of registro.values()) {
      const { l } = r
      const aVista = visiveis.has(l.id)
      r.grupo.visible = aVista
      if (!aVista) continue
      // o flexível do freio acompanha a roda: a geometria é refeita quando a suspensão ou a direção mexem
      if (l.segue) {
        const chave = `${chaveChassi}|${poses.has(l.segue)}`
        if (chave !== r.chave) {
          r.chave = chave
          const pose = poses.get(l.segue)
          const mm = pose && MM_PARA_METRO(pose)
          const { geometria, comprimento } = geometriaDoTubo(l, mm)
          r.tubo.geometry.dispose()
          r.tubo.geometry = geometria
          r.comprimento = comprimento
          r.textura.repeat.set(comprimento / PASSO_FAIXA, 1)
          if (r.conectores) {
            r.conectores.geometry.dispose()
            r.conectores.geometry = geometriaDosConectores(l, mm) ?? r.conectores.geometry
          }
          if (r.bocas) {
            r.bocas.geometry.dispose()
            r.bocas.geometry = geometriaDasBocas(l, mm) ?? r.bocas.geometry
          }
        }
      }
      const f = fluxoDaLinha(l, estado)
      const m = r.material
      if (f.fase !== undefined) r.fase = f.fase
      else r.fase += f.velocidade * dt
      r.textura.offset.x = -(r.fase / PASSO_FAIXA) % 1
      const cor =
        l.fluxo.tipo === 'freio' ? corDoFluido(estado.freio[l.fluxo.circuito as 'dianteiro' | 'traseiro'], estado.freio.falha === l.fluxo.circuito) : COR_FLUIDO[l.sistema]
      m.emissive.copy(corTemp.set(cor))
      const alvo = f.intensidade * (l.sistema === 'chicote' ? 1.6 : 2.2) + (selecionada === l.id ? 0.35 : 0)
      m.emissiveIntensity = alvo
    }
  })
  return null
}

/** Todas as linhas. */
export function Linhas() {
  const planos = useClipping()
  return (
    <group name="linhas">
      <Animacao />
      {linhas.map((l) => (
        <LinhaMesh key={l.id} l={l} planos={planos} />
      ))}
      <Componentes planos={planos} />
      <Presilhas planos={planos} />
      <Terminais planos={planos} />
    </group>
  )
}

