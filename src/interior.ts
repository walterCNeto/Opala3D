/**
 * Interior (lote 19): o que liga os ponteiros, as luzes-espia, a manivela, o banco e o porta-luvas ao estado do simulador.
 * Funções puras sobre um `Contexto`; src/useInterior.ts monta o contexto a partir dos stores a cada quadro.
 * As formas das peças (data/interior.json) só dizem QUAL fonte move cada grupo; o valor (0 a 1) sai daqui.
 */
import { DESLIGADO, circuitoPorId, energizado, type Estado } from './circuitos'
import { faseCilindro, levanteValvula, LEVANTE_VALVULA } from './motor'
import { MARCHAS, RELACAO_DIF, relacaoMarcha, type Marcha } from './transmissao'
import { fonteEletricaValida, valorEletrica } from './eletrica21'
import { FASES_ZERO, FONTES_MECANICA, anguloDaBoia, compressorAcoplado, leituraDoMedidor, valorMecanica, type Fases, type FonteMecanica } from './mecanica20'

/** Fundo de escala dos mostradores. */
export const FUNDO = { rpm: 6000, velocidade: 220, tempMin: 40, tempMax: 120 }
/** Raio do pneu (mm): 175/70 R14 rodando. A roda da peça `roda_tras_e` tem 314 mm de raio. */
export const RAIO_RODA_MM = 314
/** Voltas da manivela do vidro entre o alto e o fim do curso. */
export const VOLTAS_MANIVELA = 5

export type ChaveDeIgnicao = Estado['ignicao']

export type Contexto = {
  /** rotação equivalente do motor (rpm reais; 0 com o motor parado) */
  rpm: number
  girando: boolean
  /** ângulo do virabrequim (graus, 0–720): move pratos, travas e a bomba de óleo */
  angulo?: number
  marcha: Marcha
  /** curso do pedal da embreagem, 0 a 1 */
  embreagem: number
  /** temperatura estimada do líquido de arrefecimento (°C), do 16c */
  temperatura: number
  combustivel: number
  chave: ChaveDeIgnicao
  luzes: Estado['luzes']
  alta: boolean
  seta: Estado['seta']
  freio: boolean
  re: boolean
  /** posição (0 = atrás, 0,5 = meio, 1 = à frente) e reclinação (0 a 1) do banco dianteiro */
  bancoPosicao: number
  bancoReclinacao: number
  portaLuvas: number
  freioMao: number
  /** placa de licença traseira basculante, 0 (fechada) a 1 (deitada, com a tampa do bocal à mostra) */
  placaTraseira: number
  /** alavanca de câmbio: coluna 0..2 e linha -1..1 (src/transmissao.ts) */
  alavanca: { col: number; lin: number }
  /** alguma porta aberta (acende a luz de cortesia, circuito G) */
  porta: boolean
  /** nível do vidro de cada porta, 0 (em cima) a 1 (dentro da porta) */
  vidros: Record<string, number>
  /** posição das teclas dos vidros no console (0 descendo, 0,5 solta, 1 subindo) */
  teclasVidro?: Record<string, number>
  /** segundos desde a partida do app; só para o pisca */
  tempo: number
  /** ar-condicionado ligado no painel (a embreagem do compressor só acopla com o motor girando) e as voltas dos eixos (lote 20) */
  compressor: boolean
  fases: Fases
  /** lote 21: fusíveis queimados, a tampa da caixa de fusíveis (0 a 1), a fase do limpador (0 a 1) e a do motor do lavador */
  queimados: number[]
  caixaFusiveis: number
  limpFase: number
  lavFase: number
}

export const CONTEXTO_PARADO: Contexto = {
  rpm: 0, girando: false, marcha: 'N', embreagem: 0, temperatura: 25, combustivel: 0.6, chave: 'desligada', luzes: 'desligado',
  alta: false, seta: 'desligada', freio: false, re: false, bancoPosicao: 0.5, bancoReclinacao: 0, portaLuvas: 0, freioMao: 0, placaTraseira: 0,
  alavanca: { col: 1, lin: 0 }, porta: false, vidros: {}, tempo: 0, compressor: false, fases: FASES_ZERO,
  queimados: [], caixaFusiveis: 0, limpFase: 0, lavFase: 0,
}

const lim = (v: number, min = 0, max = 1) => Math.min(max, Math.max(min, v))

// ---------------------------------------------------------------- velocidade

/** Velocidade (km/h) do carro com a marcha engatada, a embreagem solta e o motor a `rpm`: rpm / (relação total) × perímetro da roda. */
export function velocidadeKmh(rpm: number, marcha: Marcha, embreagem = 0): number {
  const r = relacaoMarcha(marcha)
  if (r === null || embreagem > 0.5 || rpm <= 0) return 0
  const voltasRoda = rpm / (r * RELACAO_DIF) // rpm da roda
  const sinal = marcha === 'R' ? -1 : 1
  return Math.abs(sinal * voltasRoda * 2 * Math.PI * (RAIO_RODA_MM / 1000) * 0.06)
}
export const MARCHAS_COM_VELOCIDADE = MARCHAS.filter((m) => m !== 'N')

// ---------------------------------------------------------------- estado dos circuitos

/** O estado que o modo Circuitos usa, montado a partir do que o simulador tem: com o motor girando a chave está na ignição. */
export function estadoDoPainel(c: Contexto): Estado {
  return {
    ...DESLIGADO,
    ignicao: c.girando && c.chave === 'desligada' ? 'ignicao' : c.chave,
    motor: c.girando,
    luzes: c.luzes,
    alta: c.alta,
    seta: c.seta,
    freio: c.freio,
    re: c.re || c.marcha === 'R',
    porta: c.porta,
    queimados: c.queimados,
  }
}

export type LuzEspia = {
  id: string
  nome: string
  /** o trecho do data/circuitos.json que a acende: circuito, índice da cadeia e o passo (de, fio, para) */
  circuito: string
  cadeia: number
  passo: { de: string; fio: string; para: string }
  cor: string
  /** pisca com o automático das setas */
  pisca?: boolean
}

/** As luzes-espia do quadro: cada uma está ligada a um passo de um circuito (tests/interior.test.ts confere). */
export const LUZES_ESPIA: LuzEspia[] = [
  { id: 'oleo', nome: 'Pressão do óleo', circuito: 'A', cadeia: 0, passo: { de: 'painel_instrumentos', fio: 'VC', para: 'interruptor_pressao_oleo' }, cor: '#ff2a1a' },
  { id: 'carga', nome: 'Carga da bateria', circuito: 'M', cadeia: 1, passo: { de: 'regulador', fio: 'XG', para: 'painel_instrumentos' }, cor: '#ff2a1a' },
  { id: 'seta_e', nome: 'Indicador de direção E', circuito: 'H', cadeia: 1, passo: { de: 'chave_seta', fio: 'VC/VD', para: 'farolete_e' }, cor: '#34e05a', pisca: true },
  { id: 'seta_d', nome: 'Indicador de direção D', circuito: 'H', cadeia: 1, passo: { de: 'chave_seta', fio: 'VC/VD', para: 'farolete_d' }, cor: '#34e05a', pisca: true },
  { id: 'farol_alto', nome: 'Luz alta', circuito: 'F', cadeia: 2, passo: { de: 'comutador_farol', fio: 'XL', para: 'painel_instrumentos' }, cor: '#3d7bff' },
  { id: 'cortesia', nome: 'Luz de cortesia (teto)', circuito: 'G', cadeia: 1, passo: { de: 'caixa_fusiveis', fio: 'VA', para: 'luz_teto' }, cor: '#fff3c4' },
  { id: 'iluminacao', nome: 'Iluminação dos instrumentos', circuito: 'E', cadeia: 1, passo: { de: 'caixa_fusiveis', fio: 'VP', para: 'painel_instrumentos' }, cor: '#ffd27a' },
]

/** Pisca do automático: 1,5 Hz, metade do tempo aceso. */
export const piscaAceso = (t: number) => (t * 1.5) % 1 < 0.5

export function luzAcesa(l: LuzEspia, e: Estado, tempo = 0): boolean {
  return energizado({ circuito: l.circuito, cadeia: l.cadeia, ...l.passo }, e) && (!l.pisca || piscaAceso(tempo))
}

/** Os mostradores só leem com o circuito deles energizado: C (combustível) e D (temperatura) pedem a chave ligada. */
const lendo = (circuito: 'C' | 'D', c: Contexto) =>
  energizado({ circuito, cadeia: 0, ...circuitoPorId.get(circuito)!.trechos[0][1] }, estadoDoPainel(c))

// ---------------------------------------------------------------- fontes

/** Nomes que as formas usam em `fonte`; "vidro:porta_diant_e" e "luz_<id>" têm parâmetro. */
export function valorFonte(nome: string, c: Contexto): number {
  const valvula = /^valv_(\d)_(adm|esc)$/.exec(nome)
  if (valvula) return levanteValvula(faseCilindro(c.angulo ?? 0, +valvula[1]), valvula[2] as 'adm' | 'esc') / LEVANTE_VALVULA
  // a bomba de óleo gira pelo distribuidor: metade da rotação do virabrequim
  if (nome === 'bomba_oleo') return ((c.angulo ?? 0) / 2 % 360) / 360
  switch (nome) {
    case 'rpm':
      return c.girando ? lim(c.rpm / FUNDO.rpm) : 0
    case 'velocidade':
      return lim(velocidadeKmh(c.rpm, c.marcha, c.embreagem) / FUNDO.velocidade)
    case 'temperatura':
      return lendo('D', c) ? lim((c.temperatura - FUNDO.tempMin) / (FUNDO.tempMax - FUNDO.tempMin)) : 0
    case 'combustivel':
      // o ponteiro lê a haste da boia (lote 20): nível -> ângulo da haste -> resistência do reostato -> deflexão
      return lendo('C', c) ? leituraDoMedidor(anguloDaBoia(c.combustivel)) : 0
    case 'banco_posicao':
      return lim(c.bancoPosicao)
    case 'banco_reclinacao':
      return lim(c.bancoReclinacao)
    case 'portaluvas':
      return lim(c.portaLuvas)
    case 'freio_mao':
      return lim(c.freioMao)
    case 'placa_traseira':
      return lim(c.placaTraseira)
    case 'cambio_lateral':
      return lim(c.alavanca.col / 2)
    case 'cambio_frente':
      return lim((c.alavanca.lin + 1) / 2)
    default: {
      if ((FONTES_MECANICA as readonly string[]).includes(nome)) return valorMecanica(nome as FonteMecanica, c)
      const k = /^comando_vidro:(.+)$/.exec(nome)
      if (k) return c.teclasVidro?.[k[1]] ?? 0.5
      const v = /^vidro:(.+)$/.exec(nome)
      if (v) return lim(c.vidros[v[1]] ?? 0)
      const l = /^luz_(.+)$/.exec(nome)
      if (l) {
        const luz = LUZES_ESPIA.find((x) => x.id === l[1])
        return luz && luzAcesa(luz, estadoDoPainel(c), c.tempo) ? 1 : 0
      }
      if (fonteEletricaValida(nome)) return valorEletrica(nome, { ...c, freio: c.freio, re: c.re || c.marcha === 'R', caixaFusiveis: c.caixaFusiveis, compressorAcoplado: compressorAcoplado(c) })
      throw new Error(`fonte desconhecida: ${nome}`)
    }
  }
}

/** Todas as fontes que existem (os testes conferem que cada `fonte` das formas está aqui). */
export const FONTES_FIXAS = [
  'rpm', 'velocidade', 'temperatura', 'combustivel', 'banco_posicao', 'banco_reclinacao', 'portaluvas', 'freio_mao', 'placa_traseira',
  'cambio_lateral', 'cambio_frente',
]
export const fonteValida = (nome: string) =>
  FONTES_FIXAS.includes(nome) || (FONTES_MECANICA as readonly string[]).includes(nome) || fonteEletricaValida(nome) || nome === 'bomba_oleo' || /^valv_[1-6]_(adm|esc)$/.test(nome) || /^(comando_)?vidro:porta_(diant|tras)_[ed]$/.test(nome) || LUZES_ESPIA.some((l) => nome === `luz_${l.id}`)

/** O ponteiro do mostrador (graus de giro, no sentido horário visto de quem dirige) para `valor` de 0 a 1 do fundo de escala. */
export const anguloDoPonteiro = (valor: number, varredura: number) => lim(valor) * varredura
