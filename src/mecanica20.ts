/**
 * Mecânica do lote 20: o que liga as peças novas (termostato, compressor do A/C, polias, boia do tanque, ventilador do evaporador)
 * ao estado do simulador. Funções puras: src/interior.ts (valorFonte) e os testes leem daqui; as formas (data/mecanica20.json)
 * só dizem QUAL fonte move cada grupo.
 *
 * Nada aqui mede tempo de quadro: as fases (voltas) andam com a rotação da demonstração do motor.
 */
import { TERMOSTATO, aberturaTermostato } from './linhas'

export { TERMOSTATO, aberturaTermostato }

const lim = (v: number, min = 0, max = 1) => Math.min(max, Math.max(min, v))

// ---------------------------------------------------------------- arrefecimento

/** Em que circuito o líquido anda: "curto" (by-pass, termostato fechado), "radiador" (aberto) ou "misto" (abrindo). */
export type CircuitoArref = 'curto' | 'misto' | 'radiador'
export function circuitoDoArrefecimento(temperatura: number): CircuitoArref {
  const a = aberturaTermostato(temperatura)
  return a <= 0 ? 'curto' : a >= 1 ? 'radiador' : 'misto'
}

/** Curso da válvula do termostato (mm), do assento fechado ao levante máximo. */
export const LEVANTE_TERMOSTATO_MM = 9

// ---------------------------------------------------------------- ar-condicionado

/** O compressor só acopla (a embreagem magnética puxa o disco) com o A/C ligado e o motor girando a correia. */
export const compressorAcoplado = (c: { compressor: boolean; girando: boolean }) => c.compressor && c.girando
/** Folga do disco da embreagem aberta (mm): ao acoplar, o disco anda este tanto até a polia. */
export const FOLGA_EMBREAGEM_AC_MM = 3

// ---------------------------------------------------------------- fases (voltas) dos eixos que giram

/** Voltas acumuladas (só a parte fracionária importa): polias presas ao motor, rotor do compressor e ventilador do evaporador. */
export type Fases = { motor: number; compressor: number; evaporador: number }
export const FASES_ZERO: Fases = { motor: 0, compressor: 0, evaporador: 0 }
/** Voltas de cada eixo neste quadro (mutável: o AnimadorDoInterior as anda; as formas e as poses leem). */
export const fasesDeGiro: { atual: Fases } = { atual: FASES_ZERO }
/** O que as poses das peças de malha precisam do simulador (o AnimadorDoInterior atualiza a cada quadro). */
export const estadoMecanica = { acoplado: false, termostato: 0 }

export type EntradaFases = {
  /** rotação da demonstração do motor (rpm do useMotor, já na escala da animação) */
  rpmDemo: number
  girando: boolean
  compressor: boolean
  /** chave na ignição ou motor girando: o ventilador do evaporador tem corrente */
  corrente: boolean
}

/** Voltas por segundo de cada eixo: as polias com o motor; o rotor só com o compressor acoplado; o ventilador do evaporador com o A/C. */
export function voltasPorSegundo(e: EntradaFases): Fases {
  const motor = e.girando ? Math.max(0, e.rpmDemo) / 60 : 0
  return {
    motor,
    compressor: compressorAcoplado(e) ? motor * 1.3 : 0,
    evaporador: e.compressor && e.corrente ? 6 : 0,
  }
}

/** Um passo (s) das fases. */
export function passoFases(f: Fases, dt: number, e: EntradaFases): Fases {
  const v = voltasPorSegundo(e)
  const passo = (a: number, b: number) => (a + b * dt) % 1
  return { motor: passo(f.motor, v.motor), compressor: passo(f.compressor, v.compressor), evaporador: passo(f.evaporador, v.evaporador) }
}

// ---------------------------------------------------------------- tanque: boia e medidor

/** Ângulo (graus, em torno do eixo da dobradiça da haste da boia) com o tanque vazio e cheio. */
export const BOIA_VAZIO = -38
export const BOIA_CHEIO = 34

/** A boia flutua: o nível do tanque (0 a 1) leva a haste a este ângulo. */
export const anguloDaBoia = (nivel: number) => BOIA_VAZIO + lim(nivel) * (BOIA_CHEIO - BOIA_VAZIO)
/** O que o medidor entende da haste: resistência do reostato, de 0 (vazio) a 1 (cheio), e o ponteiro lê isso. */
export const leituraDoMedidor = (anguloDaHaste: number) => lim((anguloDaHaste - BOIA_VAZIO) / (BOIA_CHEIO - BOIA_VAZIO))

// ---------------------------------------------------------------- fontes

/** Nomes de `fonte` que as formas de data/mecanica20.json usam (src/interior.ts os resolve). */
export const FONTES_MECANICA = ['termostato', 'compressor_acoplado', 'fase_motor', 'fase_compressor', 'fase_evaporador', 'boia_nivel'] as const
export type FonteMecanica = (typeof FONTES_MECANICA)[number]

export type ContextoMecanica = {
  temperatura: number
  compressor: boolean
  girando: boolean
  combustivel: number
  fases: Fases
}

export function valorMecanica(nome: FonteMecanica, c: ContextoMecanica): number {
  switch (nome) {
    case 'termostato':
      return aberturaTermostato(c.temperatura)
    case 'compressor_acoplado':
      return compressorAcoplado(c) ? 1 : 0
    case 'fase_motor':
      return c.fases.motor
    case 'fase_compressor':
      return c.fases.compressor
    case 'fase_evaporador':
      return c.fases.evaporador
    case 'boia_nivel':
      return lim(c.combustivel)
  }
}
