/** Estado do interior (lote 19): chave, luzes, banco, porta-luvas, freio de mão e as vistas de câmera. */
import { useFrame } from '@react-three/fiber'
import { create } from 'zustand'
import { rpmEquivalente } from './auxiliares'
import { CONTEXTO_PARADO, type Contexto, estadoDoPainel } from './interior'
import { useStore } from './store'
import { marchaAtual, useTransmissao } from './useTransmissao'
import { useMotor } from './useMotor'
import { aberturaTermostato, compressorAcoplado, estadoMecanica, fasesDeGiro, passoFases } from './mecanica20'
import { simulacao, useLinhas } from './useLinhas'
import { alvoDoVidro, niveisVidro, passoVidro, teclaDoVidro, useVidros } from './useVidros'
import { vidrosComCorrente } from './circuitos'
import { aberturas } from './aberturas'
import { HZ_LAVADOR, entradaDoLimpador, passoLimpador } from './eletrica21'
import { useCircuitos } from './useCircuitos'
import type { VistaNome } from './vistas'

type Estado = {
  chave: Contexto['chave']
  luzes: Contexto['luzes']
  alta: boolean
  seta: Contexto['seta']
  combustivel: number
  bancoPosicao: number
  bancoReclinacao: number
  /** alvo do porta-luvas e do freio de mão (o nível anima em `niveis`) */
  portaLuvasAberto: boolean
  freioMaoPuxado: boolean
  /** placa de licença traseira aberta (dá acesso à tampa do bocal de combustível) */
  placaTraseiraAberta: boolean
  /** tampa da caixa de fusíveis aberta (lote 21) */
  caixaFusiveisAberta: boolean
  /** último pedido de vista de câmera; n distingue pedidos repetidos */
  vista: { nome: VistaNome; n: number } | null
  set: (p: Partial<Omit<Estado, 'set' | 'irParaVista'>>) => void
  irParaVista: (nome: VistaNome) => void
}

export const useInterior = create<Estado>((set) => ({
  chave: 'desligada',
  luzes: 'desligado',
  alta: false,
  seta: 'desligada',
  combustivel: 0.6,
  bancoPosicao: 0.5,
  bancoReclinacao: 0,
  portaLuvasAberto: false,
  freioMaoPuxado: false,
  placaTraseiraAberta: false,
  caixaFusiveisAberta: false,
  vista: null,
  set: (p) => set(p),
  irParaVista: (nome) => set((s) => ({ vista: { nome, n: (s.vista?.n ?? 0) + 1 } })),
}))

/** O contexto do quadro atual: o AnimadorDoInterior o atualiza antes das peças, que só leem (ProceduralPeca). */
export const quadro: { ctx: Contexto } = { ctx: CONTEXTO_PARADO }

/** Níveis animados (0 a 1) que mudam a cada quadro, fora do React. */
export const niveis = { portaLuvas: 0, freioMao: 0, placaTraseira: 0, caixaFusiveis: 0, limpFase: 0, lavFase: 0 }

const DURACAO_PORTA_LUVAS = 0.6
const DURACAO_FREIO_MAO = 0.5
const DURACAO_CAIXA = 0.6

/** Contexto do simulador agora: lê os stores, sem inscrever ninguém. */
export function contextoAtual(tempo = performance.now() / 1000): Contexto {
  const i = useInterior.getState()
  const m = useMotor.getState()
  const t = useTransmissao.getState()
  // com o modo Circuitos aberto, o painel dele é quem manda na chave, nas luzes, nas portas e nos fusíveis
  const c = useCircuitos.getState()
  const e = c.aberto ? c.estado : undefined
  return {
    ...CONTEXTO_PARADO,
    angulo: m.angulo,
    rpm: rpmEquivalente(m.rpm, m.girando),
    girando: m.girando,
    marcha: marchaAtual(),
    embreagem: t.pedal,
    temperatura: simulacao.temperatura,
    combustivel: i.combustivel,
    chave: e?.ignicao ?? i.chave,
    luzes: e?.luzes ?? i.luzes,
    alta: e?.alta ?? i.alta,
    seta: e?.seta ?? i.seta,
    freio: e?.freio ?? false,
    re: e?.re ?? false,
    porta: e?.porta ?? false,
    queimados: e?.queimados ?? [],
    caixaFusiveis: niveis.caixaFusiveis,
    limpFase: niveis.limpFase,
    lavFase: niveis.lavFase,
    bancoPosicao: i.bancoPosicao,
    bancoReclinacao: i.bancoReclinacao,
    portaLuvas: niveis.portaLuvas,
    freioMao: niveis.freioMao,
    placaTraseira: niveis.placaTraseira,
    alavanca: { col: t.alavanca.col, lin: t.alavanca.lin },
    vidros: niveisVidro,
    teclasVidro: teclas,
    tempo,
    compressor: useLinhas.getState().compressor,
    fases: fasesDeGiro.atual,
  }
}

/** Há corrente nos vidros agora (chave em ignição e disjuntor fechado)? */
export const vidroLigado = () => vidrosComCorrente(estadoDoPainel(contextoAtual()))

/** Teclas dos interruptores dos vidros: quem escreve é o animador. */
const teclas: Record<string, number> = {}

const anda = (n: number, alvo: number, dt: number, duracao: number) =>
  n < alvo ? Math.min(alvo, n + dt / duracao) : Math.max(alvo, n - dt / duracao)

/** Um só animador (dentro do Canvas): o vidro de cada porta, o porta-luvas e o freio de mão. */
export function AnimadorDoInterior() {
  useFrame(({ clock }, dt) => {
    dt = Math.min(dt, 0.1)
    const { alvo } = useVidros.getState()
    const corrente = vidroLigado()
    for (const a of aberturas) {
      if (!/^porta_/.test(a.id)) continue
      const nivel = passoVidro(niveisVidro[a.id] ?? 0, alvoDoVidro(alvo, a.id), dt, corrente)
      niveisVidro[a.id] = nivel
      teclas[a.id] = teclaDoVidro(nivel, alvoDoVidro(alvo, a.id), corrente)
      // o interruptor é momentâneo: sem corrente o comando se perde e o vidro não volta a andar sozinho
      if (!corrente && nivel !== alvoDoVidro(alvo, a.id)) useVidros.setState((s) => ({ alvo: { ...s.alvo, [a.id]: nivel } }))
    }
    const i = useInterior.getState()
    niveis.portaLuvas = anda(niveis.portaLuvas, i.portaLuvasAberto ? 1 : 0, dt, DURACAO_PORTA_LUVAS)
    niveis.freioMao = anda(niveis.freioMao, i.freioMaoPuxado ? 1 : 0, dt, DURACAO_FREIO_MAO)
    niveis.placaTraseira = anda(niveis.placaTraseira, i.placaTraseiraAberta ? 1 : 0, dt, DURACAO_FREIO_MAO)
    niveis.caixaFusiveis = anda(niveis.caixaFusiveis, i.caixaFusiveisAberta ? 1 : 0, dt, DURACAO_CAIXA)
    const circ = useCircuitos.getState()
    // o limpador: com o modo Circuitos fechado a chave "não existe": o motor só leva o braço de volta ao pé do vidro
    niveis.limpFase = passoLimpador(niveis.limpFase, dt, circ.aberto ? entradaDoLimpador(circ.estado) : { vel: 0, corrente: true })
    const lavando = circ.aberto && !!circ.estado.lavador && entradaDoLimpador(circ.estado).corrente
    niveis.lavFase = lavando ? (niveis.lavFase + HZ_LAVADOR * dt) % 1 : niveis.lavFase
    const m = useMotor.getState()
    fasesDeGiro.atual = passoFases(fasesDeGiro.atual, dt, {
      rpmDemo: m.rpm, girando: m.girando, compressor: useLinhas.getState().compressor, corrente: m.girando || i.chave !== 'desligada',
    })
    estadoMecanica.acoplado = compressorAcoplado({ compressor: useLinhas.getState().compressor, girando: m.girando })
    estadoMecanica.termostato = aberturaTermostato(simulacao.temperatura)
    quadro.ctx = contextoAtual(clock.elapsedTime)
  })
  return null
}
