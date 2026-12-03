import { sistemas } from './data'
import { AvisoCorte, NoManual } from './PartPanel'
import { chaveFiltros, filtrarAlvos, formatarTempo, lerMelhor, placar, type Marca, type Quantidade } from './quiz'
import { corDe } from './scene'
import { useStore } from './store'
import { carregados, useDetalhes } from './etapas'
import { alvoPorChave, erradas, todosAlvos, useQuiz } from './useQuiz'

export function QuizPanel() {
  const fase = useQuiz((s) => s.fase)
  const fechar = useQuiz((s) => s.fechar)
  return (
    <aside className="painel peca quiz">
      <button className="fechar" onClick={fechar} aria-label="Fechar quiz">
        ×
      </button>
      <h2>Quiz</h2>
      {fase === 'config' && <Config />}
      {fase === 'pergunta' && <PerguntaAtual />}
      {fase === 'fim' && <Fim />}
    </aside>
  )
}

const textoMarca = (m: Marca) => `${m.acertos} de ${m.total} em ${formatarTempo(m.ms)}`

function Config() {
  const { filtros, setFiltros, comecar } = useQuiz()
  const pronto = useDetalhes((s) => s.pronto)
  const disponiveis = filtrarAlvos(carregados(todosAlvos, pronto), filtros).length
  const melhor = lerMelhor(chaveFiltros(filtros))
  const alternar = (id: string) =>
    setFiltros({
      sistemas: filtros.sistemas.includes(id) ? filtros.sistemas.filter((s) => s !== id) : [...filtros.sistemas, id],
    })
  return (
    <>
      <h3>Sistemas</h3>
      <fieldset aria-label="Sistemas do quiz">
        {sistemas.map((s) => (
          <label key={s.id} className="linha">
            <input type="checkbox" checked={filtros.sistemas.includes(s.id)} onChange={() => alternar(s.id)} />
            <span className="chip" style={{ background: corDe(s.id) }} />
            {s.nome}
          </label>
        ))}
      </fieldset>
      <h3>Peças</h3>
      <label className="linha">
        <input type="checkbox" checked={filtros.internas} onChange={(e) => setFiltros({ internas: e.target.checked })} />
        Incluir as internas do motor
      </label>
      <label className="linha">
        <input type="checkbox" checked={filtros.estimadas} onChange={(e) => setFiltros({ estimadas: e.target.checked })} />
        Incluir as de forma estimada
      </label>
      <h3>Número de perguntas</h3>
      <select
        aria-label="Número de perguntas"
        value={filtros.quantidade}
        onChange={(e) =>
          setFiltros({ quantidade: (e.target.value === 'todas' ? 'todas' : +e.target.value) as Quantidade })
        }
      >
        <option value={10}>10</option>
        <option value={20}>20</option>
        <option value="todas">Todas</option>
      </select>
      <p>{disponiveis} peças com estes filtros (o par esquerdo/direito conta como uma).</p>
      {melhor && <p>Melhor placar: {textoMarca(melhor)}</p>}
      <button onClick={comecar} disabled={!disponiveis}>
        Começar
      </button>
    </>
  )
}

function PerguntaAtual() {
  const { perguntas, atual, opcoes, resposta, resultados, responder, proxima, configurar } = useQuiz()
  const verNo3D = useStore((s) => s.verNo3D)
  const raioX = useStore((s) => s.raioX)
  const p = perguntas[atual]
  const alvo = alvoPorChave.get(p.chave)!
  const identificar = p.tipo === 'identificar'
  const classe = (chave: string) => {
    if (!resposta) return 'opcao'
    if (chave === p.chave) return 'opcao certa'
    return chave === resposta.chave ? 'opcao errada' : 'opcao'
  }
  return (
    <>
      <div className="meta">
        Pergunta {atual + 1} de {perguntas.length} · {placar(resultados).acertos} certas
      </div>
      <AvisoCorte />
      {identificar ? (
        <>
          <p className="alvo">Que peça é esta?</p>
          {opcoes.map((chave) => (
            <button key={chave} className={classe(chave)} disabled={!!resposta} onClick={() => responder(chave)}>
              {alvoPorChave.get(chave)!.nome}
            </button>
          ))}
          {!resposta && (
            // o mesmo lado de antes: é o que está selecionado
            <button onClick={() => verNo3D([useStore.getState().selecionada ?? alvo.ids[0]])}>Destacar de novo</button>
          )}
        </>
      ) : (
        <>
          <p>Onde fica? Clique na peça no 3D.</p>
          <p className="alvo">{alvo.nome}</p>
          {!resposta && (
            <>
              {raioX && <p className="aviso">No raio-X a carroceria e os assoalhos não recebem clique.</p>}
              <button onClick={() => responder('')}>Não sei</button>
            </>
          )}
        </>
      )}
      {resposta && (
        <div role="status">
          <p className={`veredito ${resposta.certo ? 'certa' : 'errada'}`}>{resposta.certo ? 'Certo!' : 'Errado.'}</p>
          <p>
            É: <b>{alvo.nome}</b>
          </p>
          {!identificar && !resposta.certo && resposta.chave && <p>Você clicou em: {alvoPorChave.get(resposta.chave)!.nome}</p>}
          <NoManual key={p.chave} refs={alvo.refs} rotulo="Ver no manual" />
          <button onClick={proxima}>{atual + 1 < perguntas.length ? 'Próxima' : 'Ver placar'}</button>
        </div>
      )}
      <p>
        <button className="link" onClick={configurar}>
          Abandonar a rodada
        </button>
      </p>
    </>
  )
}

function Fim() {
  const { perguntas, resultados, duracao, melhor, recorde, refazendo, refazerErros, comecar, configurar } = useQuiz()
  const verNo3D = useStore((s) => s.verNo3D)
  const { acertos, total, percentual } = placar(resultados)
  const erros = erradas({ perguntas, resultados })
  return (
    <>
      <p className="placar">
        {acertos} de {total}
      </p>
      <p>
        {percentual}% de acerto · tempo {formatarTempo(duracao)}
      </p>
      {refazendo ? (
        <p>Rodada só dos erros: não conta para o melhor placar.</p>
      ) : recorde ? (
        <p className="aviso">Melhor placar com estes filtros!</p>
      ) : (
        melhor && <p>Melhor placar com estes filtros: {textoMarca(melhor)}</p>
      )}
      <AvisoCorte />
      {erros.length > 0 && (
        <>
          <h3>Erros</h3>
          <ul className="erros">
            {erros.map(({ chave, tipo }) => {
              const a = alvoPorChave.get(chave)!
              return (
                <li key={chave}>
                  {a.nome} <small>({tipo === 'identificar' ? 'que peça é' : 'onde fica'})</small>
                  <br />
                  <button className="link" onClick={() => verNo3D(a.ids)}>
                    ver no 3D
                  </button>
                </li>
              )
            })}
          </ul>
          <button onClick={refazerErros}>Refazer só os erros</button>
        </>
      )}
      <button onClick={comecar}>Nova rodada</button>
      <button onClick={configurar}>Mudar filtros</button>
    </>
  )
}
