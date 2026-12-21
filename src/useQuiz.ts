import { create } from 'zustand'
import { pecas, sistemas } from './data'
import {
  acertou,
  alvos,
  chaveDe,
  chaveFiltros,
  embaralhar,
  filtrarAlvos,
  guardarMelhor,
  lerMelhor,
  melhorQue,
  opcoesDe,
  placar,
  sortear,
  type Filtros,
  type Marca,
  type Pergunta,
} from './quiz'
import { mostrarPeca } from './carroceria'
import { useStore } from './store'
import { carregados, useDetalhes } from './etapas'

export const todosAlvos = alvos(pecas)
export const alvoPorChave = new Map(todosAlvos.map((a) => [a.chave, a]))

type Estado = {
  fase: 'fechado' | 'config' | 'pergunta' | 'fim'
  filtros: Filtros
  perguntas: Pergunta[]
  atual: number
  /** chaves das 4 opções da pergunta "que peça é esta?" */
  opcoes: string[]
  /** null enquanto a pergunta está sem resposta */
  resposta: { certo: boolean; chave: string } | null
  resultados: boolean[]
  inicio: number
  duracao: number
  /** rodada só com os erros da anterior: não conta para o melhor placar */
  refazendo: boolean
  melhor: Marca | null
  recorde: boolean
  /** sistemas visíveis antes de abrir o quiz, devolvidos ao fechar */
  visiveisAntes: Record<string, boolean> | null
  abrir: () => void
  fechar: () => void
  configurar: () => void
  setFiltros: (f: Partial<Filtros>) => void
  comecar: () => void
  refazerErros: () => void
  responder: (chave: string) => void
  /** clique numa peça no 3D: só responde às perguntas "onde fica?" */
  clicar: (id: string) => void
  proxima: () => void
}

/** Tira da cena o destaque, a seleção e o raio-X que o app ligou sozinho. */
function limparCena() {
  const s = useStore.getState()
  s.mostrarTudo()
  s.selecionar(null)
  if (s.raioXAuto) s.setRaioX(false)
}

/** Leva a peça à tela; o lado do par é sorteado. */
function destacar(chave: string) {
  const { ids } = alvoPorChave.get(chave)!
  useStore.getState().verNo3D([ids[Math.floor(Math.random() * ids.length)]])
}

export const erradas = (s: Pick<Estado, 'perguntas' | 'resultados'>) => s.perguntas.filter((_, i) => s.resultados[i] === false)

export const useQuiz = create<Estado>((set, get) => {
  function preparar(atual: number) {
    const { chave, tipo } = get().perguntas[atual]
    const alvo = alvoPorChave.get(chave)!
    limparCena()
    // o sistema da peça pode ter sido escondido durante a rodada
    useStore.setState((s) => {
      const visiveis = { ...s.visiveis }
      visiveis[alvo.sistema] = true
      for (const id of alvo.ids) {
        const peca = pecas.find((x) => x.id === id)
        if (peca) mostrarPeca(visiveis, peca)
      }
      return { visiveis }
    })
    set({ fase: 'pergunta', atual, resposta: null, opcoes: tipo === 'identificar' ? opcoesDe(alvo, todosAlvos) : [] })
    if (tipo === 'identificar') destacar(chave)
  }

  function iniciar(perguntas: Pergunta[], refazendo: boolean) {
    if (!perguntas.length) return
    set({ perguntas, refazendo, resultados: [], inicio: performance.now(), duracao: 0, recorde: false })
    preparar(0)
  }

  function encerrar() {
    const { resultados, duracao, refazendo, filtros } = get()
    const chave = chaveFiltros(filtros)
    let melhor = lerMelhor(chave)
    let recorde = false
    if (!refazendo) {
      const { acertos, total } = placar(resultados)
      const marca = { acertos, total, ms: duracao }
      if (melhorQue(marca, melhor)) {
        guardarMelhor(chave, marca)
        melhor = marca
        recorde = true
      }
    }
    limparCena()
    set({ fase: 'fim', melhor, recorde })
  }

  return {
    fase: 'fechado',
    filtros: { sistemas: sistemas.map((s) => s.id), internas: true, estimadas: true, quantidade: 10 },
    perguntas: [],
    atual: 0,
    opcoes: [],
    resposta: null,
    resultados: [],
    inicio: 0,
    duracao: 0,
    refazendo: false,
    melhor: null,
    recorde: false,
    visiveisAntes: null,
    abrir: () => {
      if (get().fase !== 'fechado') return
      const { visiveis } = useStore.getState()
      limparCena()
      useStore.setState({ visiveis: Object.fromEntries(sistemas.map((s) => [s.id, true])) })
      set({ fase: 'config', visiveisAntes: visiveis })
    },
    fechar: () => {
      const { visiveisAntes } = get()
      limparCena()
      if (visiveisAntes) useStore.setState({ visiveis: visiveisAntes })
      set({ fase: 'fechado', visiveisAntes: null })
    },
    configurar: () => {
      limparCena()
      set({ fase: 'config' })
    },
    setFiltros: (f) => set((s) => ({ filtros: { ...s.filtros, ...f } })),
    comecar: () => {
      // só pergunta o que já está na cena
      const alvos = carregados(todosAlvos, useDetalhes.getState().pronto)
      iniciar(sortear(filtrarAlvos(alvos, get().filtros), get().filtros.quantidade), false)
    },
    refazerErros: () => iniciar(embaralhar(erradas(get())), true),
    responder: (chave) => {
      const { fase, resposta, perguntas, atual, resultados } = get()
      if (fase !== 'pergunta' || resposta) return
      const p = perguntas[atual]
      const certo = acertou(p.chave, chave)
      set({ resposta: { certo, chave }, resultados: [...resultados, certo] })
      // o tempo para na última resposta, não no clique em "ver placar"
      if (atual === perguntas.length - 1) set((s) => ({ duracao: performance.now() - s.inicio }))
      if (p.tipo === 'localizar') destacar(p.chave)
    },
    clicar: (id) => {
      const { perguntas, atual, fase, responder } = get()
      if (fase !== 'pergunta' || perguntas[atual].tipo !== 'localizar') return
      responder(chaveDe(id))
    },
    proxima: () => {
      const { atual, perguntas, resposta } = get()
      if (!resposta) return
      if (atual + 1 < perguntas.length) preparar(atual + 1)
      else encerrar()
    },
  }
})
