/**
 * Vistas de câmera do interior e da captura (lote 19). Tudo no referencial do carro, em metros (x frente, y cima, +z direita).
 * A câmera real soma a altura do elevador (alturaDoCarro) ao y.
 */
import { MM } from './scene'

export type VistaNome = 'captura' | 'motorista' | 'banco_traseiro' | 'painel' | 'susp_tras' | 'cofre_ac' | 'escapamento' | 'fusiveis' | 'limpador' | 'tanque'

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

/** Lote 20: o eixo traseiro, as molas, os braços e os amortecedores vistos de baixo e de trás (o carro fica no elevador). */
export const VISTA_SUSP_TRAS: Vista = {
  nome: 'Suspensão traseira',
  descricao: 'Eixo rígido, molas, braços, barra lateral e amortecedores vistos por baixo, de trás e do lado direito.',
  pos: mm(-2350, -450, 1500),
  alvo: mm(-1300, 330, -80),
}

/** Lote 20: o cofre do motor com o capô aberto: compressor do A/C, bomba da direção, câmara do termostato e reservatório. */
export const VISTA_COFRE_AC: Vista = {
  nome: 'Cofre do motor (A/C)',
  descricao: 'Compressor do ar-condicionado, bomba da direção, câmara do termostato, reservatório e mangueiras, com o capô aberto.',
  pos: mm(2650, 1250, 1500),
  alvo: mm(1560, 540, 120),
  noChao: true,
}

/** Lote 20: o escapamento inteiro, do coletor ao tubo final, visto por baixo e pelo lado esquerdo. */
export const VISTA_ESCAPAMENTO: Vista = {
  nome: 'Escapamento',
  descricao: 'Coletor, tubo dianteiro, silencioso, suspensores e tubo final, vistos por baixo.',
  pos: mm(-400, -450, -1900),
  alvo: mm(-500, 260, -300),
}

/** Lote 21: a caixa de fusíveis (tampa aberta) no canto do painel, vista de dentro do carro pelo lado do passageiro. */
export const VISTA_FUSIVEIS: Vista = {
  nome: 'Caixa de fusíveis',
  descricao: 'A caixa de fusíveis com a tampa aberta, as amperagens em relevo e os relés embaixo.',
  pos: mm(150, 760, -330),
  alvo: mm(560, 700, -634),
}

/** Lote 21: o para-brisa com os dois braços e palhetas, vistos de cima e da frente, do lado do motorista. */
export const VISTA_LIMPADOR: Vista = {
  nome: 'Limpador de para-brisa',
  descricao: 'Os dois braços e palhetas sobre o vidro, o painel do cofre, os esguichos e o motor do limpador.',
  pos: mm(1500, 1800, -900),
  alvo: mm(740, 1060, -150),
  noChao: true,
}

/** Lote 22b: a traseira com o tanque, o gargalo e a placa basculante (com o corte longitudinal ligado mostra o tanque por dentro). */
export const VISTA_TANQUE: Vista = {
  nome: 'Tanque e bocal',
  descricao: 'O tanque sob o porta-malas, atrás do eixo, o gargalo e a placa traseira basculante, vistos de trás e do lado esquerdo.',
  pos: mm(-3700, 1100, -2300),
  alvo: mm(-2300, 450, 0),
  noChao: true,
}

const VISTAS_FIXAS = { tanque: VISTA_TANQUE, fusiveis: VISTA_FUSIVEIS, limpador: VISTA_LIMPADOR, motorista: VISTA_MOTORISTA, painel: VISTA_PAINEL, banco_traseiro: VISTA_BANCO_TRASEIRO, susp_tras: VISTA_SUSP_TRAS, cofre_ac: VISTA_COFRE_AC, escapamento: VISTA_ESCAPAMENTO }
export const vistaDe = (nome: VistaNome, aspecto = 16 / 9): Vista => (nome === 'captura' ? vistaCaptura(aspecto) : VISTAS_FIXAS[nome])
