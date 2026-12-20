/**
 * Liga cada modo da barra ao estado que já existia (quiz, montagem, circuitos, funcionamento, peça
 * selecionada) e trata os atalhos. A lógica dos painéis continua nos stores deles: aqui só se abre,
 * fecha e acompanha o contêiner.
 */
import { useStore } from '../store'
import { useQuiz } from '../useQuiz'
import { useMontagem } from '../useMontagem'
import { useCircuitos } from '../useCircuitos'
import { useTransmissao } from '../useTransmissao'
import { useFixadores } from '../useFixadores'
import { MODOS, painelDaFrente, useLayout, type ModoId } from './layout'

const quizAberto = () => useQuiz.getState().fase !== 'fechado'
const montagemAberta = () => useMontagem.getState().fase !== 'fechado'
/** Modos em que a peça selecionada não pode aparecer (entregaria a resposta do quiz ou desfaria a montagem). */
export const modoExclusivo = () => quizAberto() || montagemAberta() || useCircuitos.getState().aberto

export function abrirModo(id: ModoId) {
  const L = useLayout.getState()
  if (id === 'quiz') {
    if (montagemAberta()) useMontagem.getState().fechar()
    useCircuitos.getState().fechar()
    useQuiz.getState().abrir()
  } else if (id === 'montagem') {
    useCircuitos.getState().fechar()
    useMontagem.getState().abrir()
  } else if (id === 'circuitos') {
    // o quiz e a montagem têm a cena só para eles
    if (quizAberto() || montagemAberta()) return
    useCircuitos.getState().abrir()
  }
  L.abrir(id)
}

export function fecharModo(id: ModoId) {
  if (id === 'peca') {
    useStore.getState().selecionar(null)
    useFixadores.getState().selecionar(null)
    if (useStore.getState().isolado) useStore.getState().mostrarTudo()
  } else if (id === 'funcionamento') useTransmissao.getState().fecharFuncionamento()
  else if (id === 'circuitos') useCircuitos.getState().fechar()
  else if (id === 'quiz') useQuiz.getState().fechar()
  else if (id === 'montagem') useMontagem.getState().fechar()
  useLayout.getState().fechar(id)
}

/** Aberto e na frente fecha; aberto atrás vem para a frente; fechado abre. */
export function alternarModo(id: ModoId) {
  const { paineis, trazer } = useLayout.getState()
  if (!paineis[id].aberto) return abrirModo(id)
  if (painelDaFrente(paineis) === id) return fecharModo(id)
  trazer(id)
}

/** Acompanha os stores: o que abre ou fecha por outro caminho (clique na peça, botão "Funcionamento") move o painel. */
export function iniciarSincronia(): () => void {
  const L = () => useLayout.getState()
  const definir = (id: ModoId, aberto: boolean) => {
    if (L().paineis[id].aberto !== aberto) aberto ? L().abrir(id) : L().fechar(id)
  }
  const temPeca = () => !!(useStore.getState().selecionada || useFixadores.getState().selecionado || useStore.getState().isolado)
  const pecaMudou = (abriu: boolean) => {
    if (abriu && !modoExclusivo()) definir('peca', true)
    else if (!temPeca()) definir('peca', false)
  }
  const fins = [
    useQuiz.subscribe((s, antes) => s.fase !== antes.fase && definir('quiz', s.fase !== 'fechado')),
    useMontagem.subscribe((s, antes) => s.fase !== antes.fase && definir('montagem', s.fase !== 'fechado')),
    useCircuitos.subscribe((s, antes) => s.aberto !== antes.aberto && definir('circuitos', s.aberto)),
    useTransmissao.subscribe((s, antes) => s.funcionamento !== antes.funcionamento && definir('funcionamento', s.funcionamento !== null)),
    useStore.subscribe((s, antes) => {
      if (s.selecionada !== antes.selecionada || s.isolado !== antes.isolado) pecaMudou(!!s.selecionada && s.selecionada !== antes.selecionada)
    }),
    useFixadores.subscribe((s, antes) => s.selecionado !== antes.selecionado && pecaMudou(!!s.selecionado)),
  ]
  // o que já estava aberto antes de o menu montar
  definir('quiz', quizAberto())
  definir('montagem', montagemAberta())
  definir('circuitos', useCircuitos.getState().aberto)
  definir('funcionamento', useTransmissao.getState().funcionamento !== null)
  return () => fins.forEach((f) => f())
}

export type TeclaEvento = { key: string; ctrlKey?: boolean; metaKey?: boolean; altKey?: boolean; alvoEditavel?: boolean; dialogoAberto?: boolean }

/** Atalhos: 1 a 9 alternam os modos, "/" busca, Esc fecha a busca e depois o painel da frente. Devolve se tratou a tecla. */
export function tratarTecla(e: TeclaEvento): boolean {
  if (e.ctrlKey || e.metaKey || e.altKey || e.dialogoAberto) return false
  const L = useLayout.getState()
  if (e.key === 'Escape') {
    if (L.buscaAberta) {
      L.fecharBusca()
      return true
    }
    const frente = painelDaFrente(L.paineis)
    if (!frente) return false
    fecharModo(frente)
    return true
  }
  if (e.alvoEditavel) return false
  if (e.key === '/') {
    L.abrirBusca()
    return true
  }
  const modo = MODOS.find((m) => m.tecla === e.key)
  if (!modo) return false
  alternarModo(modo.id)
  return true
}
