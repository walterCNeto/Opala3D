import { Component, Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Box3, Vector3, Euler, DoubleSide, FrontSide, Mesh, type Group, type Material, type Object3D, type Plane, type Side } from 'three'
import { Outlines, useGLTF } from '@react-three/drei'
import { useThree, type ThreeEvent } from '@react-three/fiber'
import { pecas, type Peca } from './data'
import { MM, corDe, deslocamentoExplodir, useClipping } from './scene'
import { useStore } from './store'
import { useQuiz } from './useQuiz'
import { planoDeCorte } from './corte'
import { ID_CASCA, OPACIDADE_RAIOX } from './enquadrar'
import { useFoco } from './useFoco'
import { usePulso } from './usePulso'
import { useAcender } from './useBrilho'
import { existeModelo } from './modelos'
import { comCarroceria, escondidaPorCarroceria, visivelPeloSistema } from './carroceria'
import { useCarroceria, urlModelo } from './useCarroceria'
import { precompilarTransparentes } from './precompilar'
import { poupadaPeloCorte } from './motor'
import { useMovimento, useMovimentoInstancias } from './useMotor'
import { useBarraTorcida, usePoseChassi } from './useChassi'
import { usePoseTransmissao } from './useTransmissao'
import { useArrasteVolante } from './useVolante'
import { aVista, desvioDe, naBancada, useArrasteMontagem, useMontagem } from './useMontagem'
import { aberturaPorId, type Abertura } from './aberturas'
import { useDobradica } from './useAberturas'
import { ARQUIVO_DETALHE, ARQUIVO_PRINCIPAL, ehDetalhe, useDetalhes } from './etapas'
import { DRACO } from './draco'
import { QuadroFixadores } from './CamadaFixadores'
import { useSubstituida } from './useLinhas'
import { ProceduralPeca } from './ProceduralPeca'

const RAD = Math.PI / 180
const SEM_PLANOS: Plane[] = []
/** Pixels que o ponteiro pode andar e o gesto ainda contar como clique. */
const ARRASTO_MAX = 5

export type Proprio = { material: Material; lado: Side }

/** Opacidade que o material traz do arquivo (lanternas translúcidas); raio-X e foco voltam a ela. */
const opacidadeBase = (m: Material) => (m.userData.opacidadeBase as number | undefined) ?? 1

/** Cópia exclusiva da peça (o glb compartilha materiais entre peças), guardando o lado original. */
export function clonarMaterial(origem: Material): Proprio {
  const material = origem.clone()
  material.userData.opacidadeBase = origem.transparent ? origem.opacity : 1
  return { material, lado: material.side }
}

/**
 * Um conjunto de clones por node do glb e peça, guardado enquanto o glb viver e nunca descartado:
 * descartar um material logo depois da pré-compilação (a montagem dupla do StrictMode faz isso)
 * apaga um programa ainda linkando, e o navegador reclama no console (glGetProgramiv). Guardados,
 * religar um sistema também não recompila nada.
 */
const clones = new WeakMap<Object3D, Map<string, unknown>>()
function clonesDe<T>(node: Object3D, id: string, criar: () => T): T {
  let porPeca = clones.get(node)
  if (!porPeca) clones.set(node, (porPeca = new Map()))
  if (!porPeca.has(id)) porPeca.set(id, criar())
  return porPeca.get(id) as T
}

/** Aplica corte e raio-X aos materiais próprios de uma peça; no corte, os dois lados mostram o interior. */
export function useAparencia(materiais: Proprio[], casca: boolean, movel = false) {
  const planos = useClipping(movel)
  const raioX = useStore((s) => s.raioX)
  const transp = raioX && casca
  useLayoutEffect(() => {
    for (const { material, lado } of materiais) {
      material.clippingPlanes = planos
      const opacidade = transp ? OPACIDADE_RAIOX : opacidadeBase(material)
      material.transparent = opacidade < 1
      material.opacity = opacidade
      material.depthWrite = opacidade === 1
      material.side = planos || casca ? DoubleSide : lado
      material.needsUpdate = true
    }
  }, [materiais, planos, transp, casca])
  return { planos, transp }
}

/** Pré-compila os materiais transparentes quando a malha do glb entra na cena. */
export function usePrecompilar(materiais: Proprio[]) {
  const ref = useRef<Group>(null)
  const get = useThree((s) => s.get)
  useEffect(() => {
    const { gl, camera, scene } = get()
    if (ref.current) precompilarTransparentes(gl, ref.current, camera, scene)
  }, [materiais, get])
  return ref
}

// um download por arquivo: o useGLTF guarda em cache e todas as peças compartilham a mesma cena
for (const arquivo of new Set(pecas.flatMap((p) => [p.glb, p.glb_proprio].flatMap((g) => (g ? [g.split('#')[0]] : []))))) {
  // o de detalhe fica para depois do principal (Carregamento.tsx)
  if (arquivo === ARQUIVO_DETALHE) continue
  const url = urlModelo(arquivo)
  void existeModelo(url).then((existe) => existe && useGLTF.preload(url, DRACO))
}

/** true só depois de confirmado que o arquivo do glb está no servidor. */
function useModeloDisponivel(glb: string | undefined) {
  // guarda qual glb foi confirmado: ao trocar de carroceria, o novo ainda não está
  const [confirmado, setConfirmado] = useState<string>()
  useEffect(() => {
    let ativo = true
    if (glb) void existeModelo(urlModelo(glb.split('#')[0])).then((existe) => ativo && existe && setConfirmado(glb))
    return () => {
      ativo = false
    }
  }, [glb])
  return !!glb && confirmado === glb
}

function Forma({ geo }: { geo: Peca['geo'] }) {
  switch (geo.tipo) {
    case 'box':
      return <boxGeometry args={geo.dim!.map((d) => d * MM) as [number, number, number]} />
    case 'cyl':
      return <cylinderGeometry args={[geo.r! * MM, geo.r! * MM, geo.h! * MM, 24]} />
    default:
      return <sphereGeometry args={[geo.r! * MM, 20, 14]} />
  }
}

/** Tamanho (m) da bounding box local de geo, antes da rotação. */
export function tamanhoGeo(geo: Peca['geo']): [number, number, number] {
  if (geo.tipo === 'box') return geo.dim!.map((d) => d * MM) as [number, number, number]
  if (geo.tipo === 'cyl') return [2 * geo.r! * MM, geo.h! * MM, 2 * geo.r! * MM]
  return [2 * geo.r! * MM, 2 * geo.r! * MM, 2 * geo.r! * MM]
}

function Placeholder({ p, selecionada }: { p: Peca; selecionada: boolean }) {
  const raioX = useStore((s) => s.raioX)
  const planos = useClipping(poupadaPeloCorte(p))
  const casca = ID_CASCA.has(p.id)
  const transp = raioX && casca
  const monobloco = p.id === 'monobloco'
  return (
    <mesh
      // em raio-X a casca não bloqueia o clique nas peças internas
      raycast={transp ? () => null : undefined}
    >
      <Forma geo={p.geo} />
      <meshStandardMaterial
        // recriado quando o corte ou o raio-X ligam/desligam: lado e transparência pedem novo programa
        key={`${!!planos}-${transp}`}
        color={corDe(p.sistema)}
        metalness={monobloco ? 0.7 : 0.35}
        roughness={monobloco ? 0.35 : 0.55}
        transparent={transp}
        opacity={transp ? OPACIDADE_RAIOX : 1}
        depthWrite={!transp}
        clippingPlanes={planos}
        side={casca || planos ? DoubleSide : FrontSide}
      />
      {selecionada && <Outlines thickness={3} color="#ffb000" clippingPlanes={planos ?? SEM_PLANOS} />}
    </mesh>
  )
}

function GlbPeca({ p, selecionada }: { p: Peca; selecionada: boolean }) {
  const [arquivo, node] = p.glb!.split('#')
  const { scene } = useGLTF(urlModelo(arquivo), DRACO)
  const { obj, escala, offset, materiais } = useMemo(() => {
    const alvo = node ? scene.getObjectByName(node) : scene
    if (!alvo) throw new Error(`node ${node} não encontrado em ${arquivo}`)
    return clonesDe(alvo, p.id, () => {
      const o = alvo.clone(true)
      o.position.set(0, 0, 0)
      o.rotation.set(0, 0, 0)
      o.scale.set(1, 1, 1)
      o.updateMatrixWorld(true)
      const box = new Box3().setFromObject(o)
      const size = box.getSize(new Vector3())
      const centro = box.getCenter(new Vector3())
      const alvoTam = tamanhoGeo(p.geo)
      const esc = new Vector3(
        size.x > 1e-9 ? alvoTam[0] / size.x : 1,
        size.y > 1e-9 ? alvoTam[1] / size.y : 1,
        size.z > 1e-9 ? alvoTam[2] / size.z : 1,
      )
      const materiais: Proprio[] = []
      o.traverse((c) => {
        const m = c as Mesh
        if (!m.isMesh) return
        const proprios = [m.material].flat().map(clonarMaterial)
        materiais.push(...proprios)
        m.material = Array.isArray(m.material) ? proprios.map((x) => x.material) : proprios[0].material
      })
      return { obj: o, escala: esc, offset: centro.multiply(esc).negate(), materiais }
    })
  }, [scene, node, arquivo, p.id, p.geo])

  const { planos } = useAparencia(materiais, ID_CASCA.has(p.id), poupadaPeloCorte(p))
  const ref = usePrecompilar(materiais)

  return (
    <group ref={ref}>
      <group position={offset}>
        <primitive object={obj} scale={escala} />
      </group>
      {selecionada && (
        <mesh>
          <boxGeometry args={tamanhoGeo(p.geo)} />
          <meshBasicMaterial color="#ffb000" wireframe clippingPlanes={planos} />
        </mesh>
      )}
    </group>
  )
}

type DoNode = {
  proprios: Map<Mesh, Proprio>
  selecionada: boolean
  /** abertura selecionada: o contorno é só dela */
  abertura: string | null
  planos: Plane[] | null
  transp: boolean
  copias: ReturnType<typeof useMovimentoInstancias>
}

/**
 * Um objeto do node e o que há abaixo dele: malhas, cópias de instâncias (que o motor move), o filho
 * que a quantização cria e as aberturas da lataria. `raiz`: a transformação já está no grupo de fora.
 */
function Ramo({ o, raiz, dentroDe, ...n }: { o: Object3D; raiz?: boolean; dentroDe?: string } & DoNode) {
  const filhos = o.children.map((f) => {
    const abertura = aberturaPorId.get(f.name)
    if (abertura) return <Dobradica key={f.uuid} o={f} a={abertura} {...n} />
    return <Ramo key={f.uuid} o={f} dentroDe={dentroDe} {...n} />
  })
  const transformacao = raiz ? {} : { position: o.position, quaternion: o.quaternion, scale: o.scale }
  // "<id>__<k>" é uma cópia de instância; "__q" é o filho da quantização
  const ref = !raiz && /__\d+$/.test(o.name) ? n.copias(o) : undefined
  const malha = o as Mesh
  if (!malha.isMesh)
    return (
      <group ref={ref} name={o.name} {...transformacao}>
        {filhos}
      </group>
    )
  const contorno = n.selecionada && (!n.abertura || n.abertura === dentroDe)
  return (
    <mesh
      ref={ref}
      name={o.name}
      {...transformacao}
      geometry={malha.geometry}
      material={n.proprios.get(malha)!.material}
      userData={{ abertura: dentroDe }}
      // em raio-X a casca não bloqueia o clique nas peças internas
      raycast={n.transp ? () => null : Mesh.prototype.raycast}
    >
      {contorno && <Outlines thickness={3} color="#ffb000" clippingPlanes={n.planos ?? SEM_PLANOS} />}
      {filhos}
    </mesh>
  )
}

/** Capô, tampa ou porta: grupo na dobradiça, que gira. */
function Dobradica({ o, a, ...n }: { o: Object3D; a: Abertura } & DoNode) {
  const ref = useDobradica(a)
  return (
    <group position={o.position}>
      <group ref={ref}>
        <Ramo o={o} raiz dentroDe={a.id} {...n} />
      </group>
    </group>
  )
}

/** Node do glb renderizado com a transformação e a escala do próprio arquivo. */
function NodePeca({ p, selecionada }: { p: Peca; selecionada: boolean }) {
  const [arquivo, nome] = p.glb!.split('#')
  const { nodes } = useGLTF(urlModelo(arquivo), DRACO)
  // o arquivo de detalhe não repete as texturas: usa os materiais do principal, pelo nome
  const { materials } = useGLTF(urlModelo(ehDetalhe(p) ? ARQUIVO_PRINCIPAL : arquivo), DRACO)
  const node = (nodes as Record<string, Object3D>)[nome]
  if (!node) throw new Error(`node ${nome} não encontrado em ${arquivo}`)

  // um material próprio por malha
  const { proprios, materiais } = useMemo(
    () =>
      clonesDe(node, p.id, () => {
        const proprios = new Map<Mesh, Proprio>()
        node.traverse((o) => {
          const mesh = o as Mesh
          if (!mesh.isMesh) return
          const origem = mesh.material as Material
          proprios.set(mesh, clonarMaterial((ehDetalhe(p) && materials[origem.name]) || origem))
        })
        return { proprios, materiais: [...proprios.values()] }
      }),
    [node, p, materials],
  )
  const { planos, transp } = useAparencia(materiais, ID_CASCA.has(p.id), poupadaPeloCorte(p))
  const ref = usePrecompilar(materiais)
  const copias = useMovimentoInstancias(p)
  const abertura = useStore((s) => (p.id === 'monobloco' ? s.abertura : null))

  return (
    <group ref={ref} position={node.position} quaternion={node.quaternion} scale={node.scale}>
      <Ramo o={node} raiz {...{ proprios, selecionada, abertura, planos, transp, copias }} />
    </group>
  )
}

class Fallback extends Component<{ fallback: ReactNode; children: ReactNode; id: string }, { erro: boolean }> {
  state = { erro: false }
  static getDerivedStateFromError() {
    return { erro: true }
  }
  componentDidCatch(e: unknown) {
    console.warn(`[Part] glb de ${this.props.id} indisponível, usando placeholder`, e)
  }
  render() {
    return this.state.erro ? this.props.fallback : this.props.children
  }
}

/** Painel de porta, capô ou tampa: gira com a abertura em torno do pivô dela, e leva junto os fixadores. */
function NaDobradica({ abertura, children }: { abertura?: string; children: ReactNode }) {
  const a = abertura ? aberturaPorId.get(abertura) : undefined
  if (!a?.pivo) return <>{children}</>
  return <Girando a={a as typeof a & { pivo: [number, number, number] }}>{children}</Girando>
}
function Girando({ a, children }: { a: Abertura & { pivo: [number, number, number] }; children: ReactNode }) {
  const grupo = useDobradica(a)
  const [x, y, z] = a.pivo
  return (
    <group ref={grupo} position={[x * MM, y * MM, z * MM]}>
      <group position={[-x * MM, -y * MM, -z * MM]}>{children}</group>
    </group>
  )
}

const pecaPorId = new Map(pecas.map((x) => [x.id, x]))

export function Part({ p: peca }: { p: Peca }) {
  const carroceria = useCarroceria().atual
  const p = useMemo(() => comCarroceria(peca, carroceria), [peca, carroceria])
  const sistemaVisivel = useStore((s) => visivelPeloSistema(p, s.visiveis))
  // na bancada só aparecem o sistema que se monta e as peças de referência
  const bancada = useMontagem((s) => (naBancada(s.fase) ? aVista(s.sistema, p.id) : null))
  const visivel = bancada ?? sistemaVisivel
  const solta = useMontagem((s) => desvioDe(s, p.id))
  const explodir = useStore((s) => s.explodir)
  // virou linha (tubo, mangueira ou cabo): a peça antiga some enquanto a linha está à vista
  const virouLinha = useSubstituida(p.id)
  const selecionada = useStore((s) => s.selecionada === p.id)
  const selecionar = useStore((s) => s.selecionar)
  const temGlb = useModeloDisponivel(p.glb)
  // peça do segundo arquivo, que ainda não chegou
  const pendente = useDetalhes((s) => !s.pronto && ehDetalhe(p))
  const grupo = useRef<Group>(null)
  const movimento = useMovimento(p.id)
  usePoseChassi(p.id, movimento)
  usePoseTransmissao(p.id, movimento)
  useBarraTorcida(p.id, movimento)
  const arrasteVolante = useArrasteVolante(p.id)
  const arrasteMontagem = useArrasteMontagem(p.id)
  usePulso(grupo, p.id)
  useAcender(grupo, p.id)
  useFoco(grupo, p.id)

  // com glb_transform "node" a posição/rotação vêm do glb: ali só entra o deslocamento do explodir
  const { posicao, desloc, base } = useMemo(() => {
    const base = new Vector3(...p.geo.pos).multiplyScalar(MM)
    // presa a um painel (vidros, frisos, borrachas, forrações): anda com ele, e não para longe do centro do próprio sistema
    const h = p.hospedeiro ? pecaPorId.get(p.hospedeiro) : undefined
    const desloc = h ? deslocamentoExplodir(h.geo.pos, h.sistema, explodir) : deslocamentoExplodir(p.geo.pos, p.sistema, explodir)
    if (solta) desloc.add(new Vector3(...solta).multiplyScalar(MM))
    return { base, desloc, posicao: base.clone().add(desloc) }
  }, [p, explodir, solta])
  const rot = useMemo(() => {
    const r = p.geo.rot ?? [0, 0, 0]
    return new Euler(r[0] * RAD, r[1] * RAD, r[2] * RAD)
  }, [p])

  if (!visivel || pendente || virouLinha || escondidaPorCarroceria(p, carroceria)) return null
  const clique = (e: ThreeEvent<MouseEvent>) => {
    // o que o corte removeu não captura o clique: o evento segue para a peça de trás
    const { corteAtivo, corteX, corteEixo, poupaMoveis } = useStore.getState()
    const cortada = corteAtivo && !(poupaMoveis && poupadaPeloCorte(p))
    if (cortada && planoDeCorte(corteX, corteEixo).distanceToPoint(e.point) < 0) return
    e.stopPropagation()
    if (useMontagem.getState().fase !== 'fechado') return
    const abertura = (e.object.userData.abertura as string | undefined) ?? (e.nativeEvent.altKey ? p.abertura : undefined)
    const { alternarAbertura, selecionarAbertura } = useStore.getState()
    const quiz = useQuiz.getState()
    // o fim de um arraste do volante não é clique
    if (p.id === 'volante' && e.delta > ARRASTO_MAX) return
    // Alt+clique abre ou fecha, também no quiz (sem contar como resposta)
    if (abertura && e.nativeEvent.altKey) {
      if (e.delta > ARRASTO_MAX) return
      alternarAbertura(abertura)
      if (quiz.fase === 'fechado') selecionarAbertura(abertura)
    } else if (quiz.fase === 'fechado') {
      if (abertura) selecionarAbertura(abertura)
      else selecionar(p.id)
    }
    // no quiz o clique é resposta; arrastar para girar a câmera não é
    else if (e.delta <= ARRASTO_MAX) quiz.clicar(p.id)
  }
  const apertar = (e: ThreeEvent<PointerEvent>) => {
    if (useMontagem.getState().fase !== 'fechado') arrasteMontagem(e)
    else arrasteVolante?.(e)
  }
  const placeholder = <Placeholder p={p} selecionada={selecionada} />
  if (p.forma) {
    // acabamento procedural (lote 18): a geometria sai de src/acabamento_geom.ts, já nas coordenadas do carro
    return (
      <group ref={grupo} userData={{ pecaId: p.id }} position={desloc} onClick={clique} onPointerDown={apertar}>
        <group ref={movimento}>
          <NaDobradica abertura={p.abertura}>
            <Suspense fallback={null}>
              <ProceduralPeca p={p} selecionada={selecionada} />
            </Suspense>
            <QuadroFixadores p={p} base={base} node />
          </NaDobradica>
        </group>
      </group>
    )
  }
  if (p.glb && p.glb_transform === 'node') {
    // o placeholder (carregando ou erro) precisa da transformação de geo; o node do glb, não
    const reserva = (
      <group position={base} rotation={rot}>
        {placeholder}
      </group>
    )
    return (
      <group ref={grupo} userData={{ pecaId: p.id }} position={desloc} onClick={clique} onPointerDown={apertar}>
        <group ref={movimento}>
          <NaDobradica abertura={p.abertura}>
            {temGlb ? (
              <Fallback key={p.glb} id={p.id} fallback={reserva}>
                <Suspense fallback={reserva}>
                  <NodePeca p={p} selecionada={selecionada} />
                </Suspense>
              </Fallback>
            ) : (
              reserva
            )}
            <QuadroFixadores p={p} base={base} node />
          </NaDobradica>
        </group>
      </group>
    )
  }
  return (
    <group ref={grupo} userData={{ pecaId: p.id }} position={posicao} rotation={rot} onClick={clique} onPointerDown={apertar}>
      {temGlb ? (
        <Fallback id={p.id} fallback={placeholder}>
          <Suspense fallback={placeholder}>
            <GlbPeca p={p} selecionada={selecionada} />
          </Suspense>
        </Fallback>
      ) : (
        placeholder
      )}
      <QuadroFixadores p={p} base={base} node={false} />
    </group>
  )
}
