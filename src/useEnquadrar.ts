import { useCallback, useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Box3, Sphere, Vector3, type PerspectiveCamera } from 'three'
import type { OrbitControls } from 'three-stdlib'
import { planoDeCorte } from './corte'
import { alturaDoCarro, seguirCarro } from './elevador'
import {
  DURACAO_CAMERA,
  ID_CASCA,
  distanciaEnquadrar,
  escolherVista,
  gruposDePecas,
  ocultaPelaCasca,
  partesDoElevador,
} from './enquadrar'
import { useStore } from './store'
import { esperaDetalhe, useDetalhes } from './etapas'
import { cenarioNaTela, limitarAoGalpao } from './cenario'
import { useOficina } from './useOficina'

type Animacao = { inicio: number; altura: number; de: Vector3; para: Vector3; alvoDe: Vector3; alvoPara: Vector3 }

/**
 * A cada pedido de destaque, tira o plano de corte da frente das peças, leva a câmera até elas (na
 * direção atual do olhar ou num giro dela sem o elevador na frente, que fica livre também depois
 * do foco) e liga o raio-X se, dali, a carroceria esconder alguma. Devolve a função que cancela a
 * animação.
 */
export function useEnquadrar(controls: RefObject<OrbitControls | null>) {
  const atendido = useRef(0)
  const animacao = useRef<Animacao | null>(null)

  useFrame(({ camera, scene, size }) => {
    const c = controls.current
    if (!c) return
    const { destaque, raioX, corteAtivo, ligarRaioXAuto } = useStore.getState()

    // dentro do quadro, e não num efeito: um sistema recém-religado já está na cena
    // peça que ainda está para chegar: o pedido espera por ela
    if (destaque && destaque.n !== atendido.current && !esperaDetalhe(destaque.ids, useDetalhes.getState().pronto)) {
      atendido.current = destaque.n
      scene.updateMatrixWorld(true)
      const caixas = gruposDePecas(scene, new Set(destaque.ids)).map((g) => new Box3().setFromObject(g))
      if (!caixas.length) return
      const uniao = caixas.reduce((u, b) => u.union(b), new Box3())
      useStore.getState().mostrarNoCorte(uniao)
      const esfera = uniao.getBoundingSphere(new Sphere())
      const { fov } = camera as PerspectiveCamera
      const dir = camera.position.clone().sub(c.target).normalize()
      const dist = distanciaEnquadrar(esfera.radius, fov, size.width / size.height)
      const naOficina = cenarioNaTela(useStore.getState().cenario, !!useOficina.getState().partes) === 'oficina'
      const { para } = escolherVista(dir, dist, caixas, partesDoElevador(scene), naOficina ? limitarAoGalpao : undefined)
      animacao.current = {
        inicio: performance.now(),
        altura: alturaDoCarro(),
        de: camera.position.clone(),
        para,
        alvoDe: c.target.clone(),
        alvoPara: esfera.center,
      }
      if (!raioX && !destaque.ids.some((id) => ID_CASCA.has(id))) {
        const casca = gruposDePecas(scene, ID_CASCA)
        const corte = corteAtivo ? planoDeCorte(useStore.getState().corteX, useStore.getState().corteEixo) : null
        if (caixas.some((b) => ocultaPelaCasca(para, b, casca, corte))) ligarRaioXAuto()
      }
    }

    const a = animacao.current
    if (!a) return
    // o elevador subiu ou desceu no meio da animação: os extremos vão junto
    const dy = alturaDoCarro() - a.altura
    if (dy) {
      seguirCarro(a.de, a.alvoDe, dy)
      seguirCarro(a.para, a.alvoPara, dy)
      a.altura += dy
    }
    const t = Math.min(1, (performance.now() - a.inicio) / 1000 / DURACAO_CAMERA)
    const k = t * t * (3 - 2 * t)
    camera.position.lerpVectors(a.de, a.para, k)
    c.target.lerpVectors(a.alvoDe, a.alvoPara, k)
    c.update()
    if (t === 1) animacao.current = null
  })

  return useCallback(() => {
    animacao.current = null
  }, [])
}
