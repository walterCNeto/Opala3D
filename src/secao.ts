/**
 * Seção preenchida (capping por stencil): funções puras e materiais. Para cada peça cortada, as
 * faces de trás somam 1 no stencil e as da frente subtraem; onde sobra diferente de zero o plano de
 * corte está dentro do material, e ali se desenha a tampa hachurada. Vale para malhas fechadas,
 * inclusive as feitas de vários sólidos sobrepostos.
 */
import {
  AlwaysStencilFunc,
  BackSide,
  Color,
  DecrementWrapStencilOp,
  DoubleSide,
  FrontSide,
  IncrementWrapStencilOp,
  MeshBasicMaterial,
  MeshStandardMaterial,
  NotEqualStencilFunc,
  ReplaceStencilOp,
  type Box3,
  type Plane,
  type Side,
} from 'three'
import type { EixoCorte } from './corte'

/** Sem tampa: as duas carrocerias são cascas abertas, sem interior a preencher. */
export const SEM_TAMPA = new Set(['monobloco'])

/**
 * Retângulo (mundo, m) que cobre a seção de uma peça: a caixa dela projetada no plano do corte.
 * null = o plano não atravessa a caixa.
 */
export function quadroDaSecao(caixa: Box3, valor: number, eixo: EixoCorte) {
  if (caixa.isEmpty() || valor <= caixa.min[eixo] || valor >= caixa.max[eixo]) return null
  const u = eixo === 'x' ? 'z' : 'x'
  const pos: [number, number, number] = [0, (caixa.min.y + caixa.max.y) / 2, 0]
  pos[eixo === 'x' ? 0 : 2] = valor
  pos[u === 'x' ? 0 : 2] = (caixa.min[u] + caixa.max[u]) / 2
  return {
    pos,
    giroY: eixo === 'x' ? Math.PI / 2 : 0,
    tam: [caixa.max[u] - caixa.min[u] + 0.004, caixa.max.y - caixa.min.y + 0.004] as [number, number],
  }
}

/** Luminância mínima da tampa: abaixo disso o ferro fundido vira uma mancha preta. */
const LUZ_MINIMA = 0.07
const luz = (c: Color) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b

/** Cor da tampa e dos traços da hachura (claros em material escuro, escuros em material claro). */
export function coresDaTampa(base: Color) {
  const cor = base.clone()
  const l = luz(cor)
  if (l < LUZ_MINIMA) cor.addScalar(LUZ_MINIMA - l)
  const traco = luz(cor) < 0.2 ? cor.clone().lerp(new Color(1, 1, 1), 0.3) : cor.clone().multiplyScalar(0.3)
  return { cor, traco }
}

/** Passo e largura do traço da hachura, em pixels do framebuffer. */
export const PASSO_HACHURA = 8
export const LARGURA_TRACO = 1.4

/** Material que só escreve no stencil: conta as faces de um lado, sem olhar a profundidade. */
function contador(lado: Side, plano: Plane) {
  const op = lado === BackSide ? IncrementWrapStencilOp : DecrementWrapStencilOp
  return new MeshBasicMaterial({
    side: lado,
    clippingPlanes: [plano],
    colorWrite: false,
    depthWrite: false,
    depthTest: false,
    stencilWrite: true,
    stencilFunc: AlwaysStencilFunc,
    stencilFail: op,
    stencilZFail: op,
    stencilZPass: op,
  })
}

export const contadores = (plano: Plane) => [contador(BackSide, plano), contador(FrontSide, plano)]

/** Material da tampa de uma peça; `sentido` (±1) inclina a hachura, para separar peças vizinhas. */
export function materialDaTampa(sentido: number) {
  const traco = { value: new Color() }
  const material = new MeshStandardMaterial({
    side: DoubleSide,
    metalness: 0.1,
    roughness: 0.8,
    stencilWrite: true,
    stencilRef: 0,
    stencilFunc: NotEqualStencilFunc,
    stencilFail: ReplaceStencilOp,
    stencilZFail: ReplaceStencilOp,
    stencilZPass: ReplaceStencilOp,
  })
  material.onBeforeCompile = (s) => {
    s.uniforms.traco = traco
    s.uniforms.sentido = { value: sentido }
    s.fragmentShader = `uniform vec3 traco;\nuniform float sentido;\n${s.fragmentShader}`.replace(
      '#include <color_fragment>',
      `#include <color_fragment>
      float faixa = mod(gl_FragCoord.x + sentido * gl_FragCoord.y, ${PASSO_HACHURA.toFixed(1)});
      diffuseColor.rgb = mix(traco, diffuseColor.rgb, smoothstep(${LARGURA_TRACO.toFixed(1)} - 0.5, ${LARGURA_TRACO.toFixed(1)} + 0.5, faixa));`,
    )
  }
  material.customProgramCacheKey = () => 'tampa-hachurada'
  return { material, traco: traco.value }
}
