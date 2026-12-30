import { useMemo } from 'react'
import { Vector3, type Plane } from 'three'
import { planoDeCorte } from './corte'
import { pecas } from './data'
import { useStore } from './store'

export const MM = 1 / 1000
export const LIFT_H = 1.8 // m — carro erguido
export const CAR_CENTER: [number, number, number] = [0, LIFT_H + 0.6, 0]

export const COR_SISTEMA: Record<string, string> = {
  estrutura: '#14161a',
  susp_diant: '#2f80ed',
  direcao: '#f2994a',
  susp_tras: '#27ae60',
  eixo_traseiro: '#9b51e0',
  freios: '#eb5757',
  motor: '#e0b400',
  transmissao: '#56ccf2',
  escapamento: '#8d6e63',
  rodas: '#bdbdbd',
  eletrica: '#ff5c8a',
  chicote: '#00b8a9',
  carroceria: '#9aa3ad',
  acabamento: '#c9ced4',
  // lote 20
  susp_tras_borrachas: '#1e8449',
  arrefecimento: '#39d98a',
  escapamento_fixacao: '#a1887f',
  combustivel: '#ffc400',
  ar_condicionado: '#4dd0ff',
  direcao_hidraulica: '#ff7043',
}
export const corDe = (sistema: string) => COR_SISTEMA[sistema] ?? '#888888'

/** Centro de cada sistema (média das posições, em metros) para o vetor de explosão. */
export const centroSistema: Record<string, Vector3> = (() => {
  const soma: Record<string, { v: Vector3; n: number }> = {}
  for (const p of pecas) {
    if (p.sistema === 'motor' && p.forma) continue // o motor por dentro (lote 23) não desloca a vista explodida do resto
    const s = (soma[p.sistema] ??= { v: new Vector3(), n: 0 })
    s.v.add(new Vector3(...p.geo.pos).multiplyScalar(MM))
    s.n++
  }
  return Object.fromEntries(Object.entries(soma).map(([k, s]) => [k, s.v.divideScalar(s.n)]))
})()

/** Deslocamento (m) que o controle "Explodir" dá a uma peça: para longe do centro do sistema dela. */
export function deslocamentoExplodir(pos: [number, number, number], sistema: string, explodir: number): Vector3 {
  const centro = centroSistema[sistema]
  return new Vector3(...pos).multiplyScalar(MM).sub(centro ?? new Vector3()).multiplyScalar(explodir * 1.5)
}

/** Planos de corte das peças do carro; null (e não undefined, que o R3F ignora) quando desligado. */
export function useClipping(movel = false): Plane[] | null {
  const ativo = useStore((s) => s.corteAtivo && !(movel && s.poupaMoveis))
  const x = useStore((s) => s.corteX)
  const eixo = useStore((s) => s.corteEixo)
  return useMemo(() => (ativo ? [planoDeCorte(x, eixo)] : null), [ativo, x, eixo])
}
