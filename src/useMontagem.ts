/** Estado do quiz de montagem e o arraste das peças no 3D. */
import { useThree, type ThreeEvent } from '@react-three/fiber'
import { Plane, Raycaster, Vector2, Vector3 } from 'three'
import type { OrbitControls } from 'three-stdlib'
import { create } from 'zustand'
import {
  caixaDe,
  dicaDe,
  encaixa,
  espalhar,
  faltamAntes,
  guardarTempo,
  lerTempo,
  montagemPorId,
  montagens,
  pecaPorId,
  pecasDe,
  proximas,
  type Vetor,
} from './montagem'
import { MM } from './scene'
import { useChassi } from './useChassi'
import { useMotor } from './useMotor'
import { useQuiz } from './useQuiz'
import { useStore } from './store'

type Estado = {
  fase: 'fechado' | 'config' | 'montando' | 'fim'
  sistema: string
  /** deslocamento (mm) das peças ainda fora do lugar */
  soltas: Record<string, Vetor>
  colocadas: string[]
  arrastando: { id: string; desvio: Vetor } | null
  /** peça cujo lugar aparece marcado (na mão ou apontada pela dica) */
  alvo: string | null
  mensagem: string
  erros: number
  inicio: number
  duracao: number
  melhor: number | null
  recorde: boolean
  /** muda a cada rodada: a câmera enquadra a bancada */
  rodada: number
  antes: { elevador: boolean; visiveis: Record<string, boolean> } | null
  abrir: () => void
  fechar: () => void
  configurar: () => void
  escolher: (sistema: string) => void
  comecar: () => void
  pegar: (id: string) => void
  mover: (desvio: Vetor) => void
  soltar: () => void
  dica: () => void
}

/** Deixa o carro parado, inteiro e no chão, como a montagem pede. */
function prepararCena() {
  useChassi.getState().zerar()
  useMotor.getState().setAngulo(0)
  const s = useStore.getState()
  s.mostrarTudo()
  s.selecionar(null)
  s.abrirTudo(false)
  s.setExplodir(0)
  s.setRaioX(false)
  s.setCorteAtivo(false)
  s.setElevador(false)
}

export const useMontagem = create<Estado>((set, get) => ({
  fase: 'fechado',
  sistema: montagens[0].id,
  soltas: {},
  colocadas: [],
  arrastando: null,
  alvo: null,
  mensagem: '',
  erros: 0,
  inicio: 0,
  duracao: 0,
  melhor: null,
  recorde: false,
  rodada: 0,
  antes: null,
  abrir: () => {
    if (get().fase !== 'fechado') return
    useQuiz.getState().fechar()
    const { elevador, visiveis } = useStore.getState()
    prepararCena()
    set({ fase: 'config', antes: { elevador, visiveis } })
  },
  fechar: () => {
    const { antes, fase } = get()
    if (fase === 'fechado') return
    if (antes) {
      useStore.getState().setElevador(antes.elevador)
      useStore.setState({ visiveis: antes.visiveis })
    }
    set({ fase: 'fechado', antes: null, soltas: {}, colocadas: [], arrastando: null, alvo: null })
  },
  configurar: () => set({ fase: 'config', soltas: {}, colocadas: [], arrastando: null, alvo: null }),
  escolher: (sistema) => set({ sistema }),
  comecar: () => {
    prepararCena()
    const { sistema, rodada } = get()
    set({
      fase: 'montando',
      soltas: espalhar(pecasDe(montagemPorId.get(sistema)!)),
      colocadas: [],
      arrastando: null,
      alvo: null,
      mensagem: 'Arraste cada peça até o lugar dela.',
      erros: 0,
      inicio: performance.now(),
      duracao: 0,
      recorde: false,
      melhor: lerTempo(sistema),
      rodada: rodada + 1,
    })
  },
  pegar: (id) => {
    const { fase, soltas, sistema, colocadas } = get()
    if (fase !== 'montando' || !soltas[id]) return
    set({ arrastando: { id, desvio: soltas[id] }, alvo: id, mensagem: dicaDe(montagemPorId.get(sistema)!, id, colocadas) })
  },
  mover: (desvio) => set((s) => (s.arrastando ? { arrastando: { ...s.arrastando, desvio } } : s)),
  soltar: () => {
    const { arrastando, soltas, sistema, colocadas, erros, inicio, melhor } = get()
    if (!arrastando) return
    const { id, desvio } = arrastando
    const m = montagemPorId.get(sistema)!
    const base = { arrastando: null, alvo: null }
    // longe do lugar: a peça fica onde foi largada
    if (!encaixa(desvio)) return set({ ...base, soltas: { ...soltas, [id]: desvio } })
    // no lugar, mas fora de ordem: volta para onde estava
    if (faltamAntes(m, id, colocadas).length)
      return set({ ...base, erros: erros + 1, mensagem: `Ainda não. ${dicaDe(m, id, colocadas)}` })
    const resto = { ...soltas }
    delete resto[id]
    const novas = [...colocadas, id]
    if (Object.keys(resto).length)
      return set({ ...base, soltas: resto, colocadas: novas, mensagem: `Encaixou: ${pecaPorId.get(id)!.nome}.` })
    const duracao = performance.now() - inicio
    const recorde = melhor === null || duracao < melhor
    if (recorde) guardarTempo(sistema, duracao)
    set({ ...base, soltas: resto, colocadas: novas, fase: 'fim', duracao, recorde, melhor: recorde ? duracao : melhor, mensagem: '' })
  },
  dica: () => {
    const { fase, sistema, colocadas } = get()
    if (fase !== 'montando') return
    const m = montagemPorId.get(sistema)!
    const id = proximas(m, colocadas)[0]
    if (id) set({ alvo: id, mensagem: `Agora: ${dicaDe(m, id, colocadas)} O lugar dela está marcado.` })
  },
}))

/** true com as peças na bancada (montando ou vendo o resultado). */
export const naBancada = (fase: Estado['fase']) => fase === 'montando' || fase === 'fim'

/** Peças à vista durante a montagem: as do sistema e as de referência. */
export function aVista(sistema: string, id: string) {
  const m = montagemPorId.get(sistema)!
  return m.base.includes(id) || m.passos.some((p) => p.includes(id))
}

/** Deslocamento (mm) atual de uma peça, ou undefined se ela está no lugar. */
export const desvioDe = (s: Estado, id: string) => (s.arrastando?.id === id ? s.arrastando.desvio : s.soltas[id])

/** Pega a peça solta e a leva num plano de frente para a câmera que passa pelo lugar dela. */
export function useArrasteMontagem(id: string) {
  const get = useThree((s) => s.get)
  return (e: ThreeEvent<PointerEvent>) => {
    const desvio0 = useMontagem.getState().soltas[id]
    if (!desvio0 || e.nativeEvent.button !== 0) return
    e.stopPropagation()
    const { camera, gl, controls } = get()
    const orbita = controls as OrbitControls | null
    if (orbita) orbita.enabled = false
    const carro = e.eventObject.parent!
    const centro = new Vector3(...caixaDe(pecaPorId.get(id)!).centro)
    const noMundo = (d: Vetor) => carro.localToWorld(centro.clone().add(new Vector3(...d)).multiplyScalar(MM))
    const plano = new Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new Vector3()), noMundo([0, 0, 0]))
    const raio = new Raycaster()
    const noPlano = (x: number, y: number) => {
      const q = gl.domElement.getBoundingClientRect()
      raio.setFromCamera(new Vector2(((x - q.left) / q.width) * 2 - 1, 1 - ((y - q.top) / q.height) * 2), camera)
      return raio.ray.intersectPlane(plano, new Vector3())
    }
    // o centro da peça, visto da câmera, levado ao plano: pegar não a faz pular na tela
    const atual = noMundo(desvio0)
    raio.set(camera.position, atual.clone().sub(camera.position).normalize())
    const centroNoPlano = raio.ray.intersectPlane(plano, new Vector3()) ?? atual
    const inicio = noPlano(e.nativeEvent.clientX, e.nativeEvent.clientY)
    if (!inicio) return
    const folga = centroNoPlano.clone().sub(inicio)
    useMontagem.getState().pegar(id)
    let andou = false
    const mover = (ev: PointerEvent) => {
      const p = noPlano(ev.clientX, ev.clientY)
      if (!p) return
      andou = true
      const local = carro.worldToLocal(p.add(folga)).divideScalar(MM).sub(centro)
      useMontagem.getState().mover(local.toArray() as Vetor)
    }
    const soltar = () => {
      window.removeEventListener('pointermove', mover)
      window.removeEventListener('pointerup', soltar)
      window.removeEventListener('pointercancel', soltar)
      if (orbita) orbita.enabled = true
      // um toque sem arrastar só mostra a dica: a peça não sai do lugar
      if (!andou) useMontagem.getState().mover(desvio0)
      useMontagem.getState().soltar()
    }
    window.addEventListener('pointermove', mover)
    window.addEventListener('pointerup', soltar)
    window.addEventListener('pointercancel', soltar)
  }
}
