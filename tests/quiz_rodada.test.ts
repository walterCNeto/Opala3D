import { beforeEach, describe, expect, it } from 'vitest'
import { useStore } from '../src/store'
import { alvoPorChave, erradas, useQuiz } from '../src/useQuiz'

const q = () => useQuiz.getState()
const pergunta = () => q().perguntas[q().atual]

/** Responde a rodada inteira, errando as perguntas de índice par. */
function jogar() {
  while (q().fase === 'pergunta') {
    const { chave, tipo } = pergunta()
    const certo = q().atual % 2 === 1
    if (tipo === 'localizar') q().clicar(certo ? alvoPorChave.get(chave)!.ids.at(-1)! : 'peca_errada')
    else q().responder(certo ? chave : '')
    q().proxima()
  }
}

describe('rodada do quiz', () => {
  beforeEach(() => q().fechar())

  it('abre com tudo visível e devolve a visibilidade ao fechar', () => {
    useStore.getState().toggleSistema('rodas')
    q().abrir()
    expect(useStore.getState().visiveis.rodas).toBe(true)
    q().fechar()
    expect(useStore.getState().visiveis.rodas).toBe(false)
    useStore.getState().toggleSistema('rodas')
  })

  it('destaca a peça só na pergunta "que peça é esta?" e ignora cliques nela', () => {
    q().abrir()
    q().comecar()
    while (pergunta().tipo !== 'identificar') {
      q().responder('')
      q().proxima()
    }
    expect(alvoPorChave.get(pergunta().chave)!.ids).toContain(useStore.getState().selecionada)
    q().clicar(useStore.getState().selecionada!)
    expect(q().resposta).toBeNull()
  })

  it('na pergunta "onde fica?" nada fica selecionado antes da resposta', () => {
    q().abrir()
    q().comecar()
    while (pergunta().tipo !== 'localizar') {
      q().responder('')
      q().proxima()
    }
    expect(useStore.getState().selecionada).toBeNull()
  })

  it('termina com os erros e refaz só eles', () => {
    q().abrir()
    q().comecar()
    jogar()
    expect(q().fase).toBe('fim')
    expect(q().resultados.filter(Boolean)).toHaveLength(5)
    const erros = erradas(q()).map((p) => p.chave)
    expect(erros).toHaveLength(5)
    q().refazerErros()
    expect(q().refazendo).toBe(true)
    expect(q().perguntas.map((p) => p.chave).sort()).toEqual(erros.sort())
  })

  it('o raio-X que o app ligou sai na pergunta seguinte; o do usuário fica', () => {
    q().abrir()
    q().comecar()
    useStore.getState().ligarRaioXAuto()
    q().responder('')
    q().proxima()
    expect(useStore.getState().raioX).toBe(false)
    useStore.getState().setRaioX(true)
    q().responder('')
    q().proxima()
    expect(useStore.getState().raioX).toBe(true)
    useStore.getState().setRaioX(false)
  })
})
