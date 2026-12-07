/**
 * Vistas de câmera do interior e da captura (lote 19). Tudo no referencial do carro, em metros (x frente, y cima, +z direita).
 * A câmera real soma a altura do elevador (alturaDoCarro) ao y.
 */
import { MM } from './scene'

export type VistaNome = 'captura' | 'motorista' | 'banco_traseiro' | 'painel'

export type Vista = {
  nome: string
  descricao: string
  /** olho e alvo, em metros no referencial do carro */
  pos: [number, number, number]
  alvo: [number, number, number]
  /** o carro desce do elevador (para as capturas) */
  noChao?: boolean
}

const mm = (x: number, y: number, z: number): [number, number, number] => [x * MM, y * MM, z * MM]

/**
 * Preset das capturas: carro no chão, câmera a ~1,2 m (a altura do teto é 1,39 m), a 7,2 m do centro do carro, a 38° da
 * frente para o lado do motorista, de modo que o carro inteiro caiba em 16:9 mesmo com as portas abertas.
 */
export const DISTANCIA_CAPTURA = 7.2
export function vistaCaptura(aspecto = 16 / 9): Vista {
  const alvo: [number, number, number] = [-0.25, 0.62, 0]
  const az = (38 * Math.PI) / 180
  // tela mais estreita que 16:9: afasta, para o comprimento do carro continuar cabendo
  const d = DISTANCIA_CAPTURA * Math.max(1, 16 / 9 / aspecto)
  return {
    nome: 'Captura',
    descricao: 'Carro no chão, câmera na altura do carro, carro inteiro enquadrado.',
    pos: [alvo[0] + d * Math.cos(az), 1.2, alvo[2] - d * Math.sin(az)],
    alvo,
    noChao: true,
  }
}

/** Olho do motorista (o assento do banco E no meio do curso) olhando o quadro de instrumentos por cima do volante. */
export const VISTA_MOTORISTA: Vista = {
  nome: 'Vista do motorista',
  descricao: 'Do banco do motorista, olhando o quadro de instrumentos por cima do volante.',
  pos: mm(-150, 1215, -385),
  alvo: mm(500, 935, -385),
}

/** O quadro de instrumentos de perto, visto do centro do painel (o volante fica de fora do enquadramento). */
export const VISTA_PAINEL: Vista = {
  nome: 'Vista do painel',
  descricao: 'O quadro de instrumentos (velocímetro, conta-giros, combustível e temperatura) de perto.',
  pos: mm(300, 1010, 0),
  alvo: mm(494, 930, -382),
}

/** Do meio do banco traseiro, olhando a traseira dos bancos dianteiros, o console e o painel. */
export const VISTA_BANCO_TRASEIRO: Vista = {
  nome: 'Vista do banco traseiro',
  descricao: 'Do meio do banco traseiro, olhando os bancos da frente, o console e o painel.',
  pos: mm(-980, 1140, 0),
  alvo: mm(300, 880, 0),
}

export const vistaDe = (nome: VistaNome, aspecto = 16 / 9): Vista =>
  nome === 'captura' ? vistaCaptura(aspecto) : nome === 'motorista' ? VISTA_MOTORISTA : nome === 'painel' ? VISTA_PAINEL : VISTA_BANCO_TRASEIRO
