import { Suspense, lazy, useEffect, useRef } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import { pecas } from './data'
import { idsEmFoco } from './foco'
import { Workshop } from './Workshop'
import { Part } from './Part'
import { Fixadores } from './CamadaFixadores'
import { Linhas } from './CamadaLinhas'
import { useFixadores } from './useFixadores'
import { useLinhas } from './useLinhas'
import { PartPanel } from './PartPanel'
import { useQuiz } from './useQuiz'
import { Controls } from './Controls'
import { Faiscas, Relogio } from './Faiscas'
import { Secoes } from './Secoes'
import { useEnquadrar } from './useEnquadrar'
import { CAR_CENTER, LIFT_H } from './scene'
import { useStore } from './store'
import { AvisoDetalhes, Etapas } from './Carregamento'
import { MarcaDoAlvo, useCameraDaBancada } from './Bancada'
import { useMontagem } from './useMontagem'
import { useCircuitos } from './useCircuitos'
import { SimuladorTransmissao, useTransmissao } from './useTransmissao'
import { useChassi } from './useChassi'
import { useMotor } from './useMotor'
import { useDetalhes } from './etapas'
import { RotulosDesmontagem } from './RotulosDesmontagem'
import { JatoBomba } from './JatoBomba'
import { useAuxiliares } from './useAuxiliares'
import { FOV } from './cenario'
import { Ambiente, CargaOficina, Fundo, LimiteCamera, Sombra } from './Ambientacao'
import { AnimadorDoInterior, useInterior } from './useInterior'
import { vistaDe } from './vistas'
import { alturaDoCarro, curso } from './elevador'

/** O painel do quiz só é baixado quando o quiz é aberto. */
const QuizPanel = lazy(() => import('./QuizPanel').then((m) => ({ default: m.QuizPanel })))
const MontagemPanel = lazy(() => import('./MontagemPanel').then((m) => ({ default: m.MontagemPanel })))
/** O modo Circuitos (painel, fios e corrente) também só chega quando é aberto. */
const CircuitosPanel = lazy(() => import('./CircuitosPanel').then((m) => ({ default: m.CircuitosPanel })))
const CircuitosCamada = lazy(() => import('./CircuitosCamada').then((m) => ({ default: m.CircuitosCamada })))
/** O painel Funcionamento da transmissão só é baixado quando é aberto. */
const PainelFuncionamento = lazy(() => import('./PainelFuncionamento'))

function Rig() {
  const controls = useRef<OrbitControlsImpl>(null)
  const camera = useThree((s) => s.camera)
  const porBaixo = useStore((s) => s.porBaixo)
  const get = useThree((s) => s.get)

  // só no servidor de desenvolvimento: câmera à mão para capturas de tela
  useEffect(() => {
    if (import.meta.env.DEV) Object.assign(window, { __cena: get, __estado: { transmissao: useTransmissao, loja: useStore, interior: useInterior, fixadores: useFixadores, linhas: useLinhas, chassi: useChassi, motor: useMotor, detalhes: useDetalhes, auxiliares: useAuxiliares, circuitos: useCircuitos } })
  }, [get])

  const cancelar = useEnquadrar(controls)
  useCameraDaBancada(controls, cancelar)

  // vistas do interior e da captura (lote 19): a câmera vai de uma vez, no referencial do carro
  const pedidoDeVista = useInterior((s) => s.vista)
  const tela = useThree((s) => s.size)
  useEffect(() => {
    if (!pedidoDeVista || !controls.current) return
    cancelar()
    const v = vistaDe(pedidoDeVista.nome, tela.width / tela.height)
    if (v.noChao) {
      useStore.getState().setElevador(false)
      curso.valor = 0
    }
    const y = alturaDoCarro()
    camera.position.set(v.pos[0], v.pos[1] + y, v.pos[2])
    controls.current.target.set(v.alvo[0], v.alvo[1] + y, v.alvo[2])
    controls.current.update()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pedidoDeVista?.n])

  useEffect(() => {
    if (!porBaixo || !controls.current) return
    cancelar()
    // câmera entre o piso e o carro, olhando para cima
    camera.position.set(2.6, LIFT_H - 1.3, 2.2)
    controls.current.target.set(0, LIFT_H + 0.3, 0)
    controls.current.update()
  }, [porBaixo, camera, cancelar])

  return (
    <OrbitControls
      ref={controls}
      makeDefault
      // o usuário pegou a câmera: a animação de enquadramento para e o foco do destaque se solta
      onStart={() => {
        cancelar()
        useStore.getState().soltarFoco()
      }}
      target={CAR_CENTER}
      minPolarAngle={0}
      maxPolarAngle={Math.PI}
      minDistance={0.5}
      maxDistance={20}
    />
  )
}

/** Esc desfaz o isolamento e o foco do destaque; com o visualizador de figuras aberto, o Esc é dele. */
function useEscMostraTudo() {
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.defaultPrevented || document.querySelector('dialog[open]')) return
      // no modo Circuitos o foco é do circuito
      if (useCircuitos.getState().aberto) return
      const { isolado, destaque, focoSolto, mostrarTudo } = useStore.getState()
      if (idsEmFoco(isolado, destaque, performance.now(), focoSolto)) mostrarTudo()
    }
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [])
}

export default function App() {
  const selecionar = useStore((s) => s.selecionar)
  const quiz = useQuiz((s) => s.fase !== 'fechado')
  const montagem = useMontagem((s) => s.fase !== 'fechado')
  const circuitos = useCircuitos((s) => s.aberto)
  const funcionamento = useTransmissao((s) => s.funcionamento !== null)
  useEscMostraTudo()
  return (
    <>
      <Canvas
        camera={{ position: [5.5, 3.6, 5.5], fov: FOV, near: 0.05, far: 100 }}
        dpr={[1, 1.5]}
        gl={{ localClippingEnabled: true, stencil: true }}
        // no quiz, clicar no vazio não pode apagar o contorno da peça perguntada
        onPointerMissed={() => {
          if (quiz || montagem) return
          selecionar(null)
          useFixadores.getState().selecionar(null)
        }}
      >
        <Fundo />
        <Ambiente />
        <hemisphereLight args={['#ffffff', '#6b6f73', 0.7]} />
        <directionalLight position={[4, 8, 5]} intensity={1.6} />
        <directionalLight position={[-5, 3, -4]} intensity={0.6} />
        <Relogio />
        <AnimadorDoInterior />
        <Etapas />
        <CargaOficina />
        <SimuladorTransmissao />
        <Workshop>
          <Faiscas />
          <RotulosDesmontagem />
          <JatoBomba />
          <MarcaDoAlvo />
          {circuitos && (
            <Suspense fallback={null}>
              <CircuitosCamada />
            </Suspense>
          )}
          <Fixadores />
          <Linhas />
          {pecas.map((p) => (
            <Part key={p.id} p={p} />
          ))}
        </Workshop>
        <Secoes />
        <Rig />
        <LimiteCamera />
        <Sombra />
      </Canvas>
      <Controls />
      <AvisoDetalhes />
      {funcionamento && !quiz && !montagem && (
        <Suspense fallback={null}>
          <PainelFuncionamento />
        </Suspense>
      )}
      {quiz || montagem || circuitos ? (
        <Suspense fallback={null}>
          {quiz ? <QuizPanel /> : montagem ? <MontagemPanel /> : <CircuitosPanel />}
        </Suspense>
      ) : (
        <PartPanel />
      )}
    </>
  )
}
