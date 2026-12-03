import { useEffect, useState } from 'react'
import { montagemPorId, montagens, pecasDe, proximas } from './montagem'
import { formatarTempo } from './quiz'
import { esperaDetalhe, useDetalhes } from './etapas'
import { useMontagem } from './useMontagem'

export function MontagemPanel() {
  const fase = useMontagem((s) => s.fase)
  const fechar = useMontagem((s) => s.fechar)
  return (
    <aside className="painel peca quiz">
      <button className="fechar" onClick={fechar} aria-label="Fechar montagem">
        ×
      </button>
      <h2>Monte o sistema</h2>
      {fase === 'config' && <Config />}
      {fase === 'montando' && <Montando />}
      {fase === 'fim' && <Fim />}
    </aside>
  )
}

function Config() {
  const { sistema, escolher, comecar } = useMontagem()
  const pronto = useDetalhes((s) => s.pronto)
  const m = montagemPorId.get(sistema)!
  const esperando = esperaDetalhe([...m.base, ...pecasDe(m)], pronto)
  return (
    <>
      <h3>Sistema</h3>
      <select aria-label="Sistema a montar" value={sistema} onChange={(e) => escolher(e.target.value)}>
        {montagens.map((x) => (
          <option key={x.id} value={x.id}>
            {x.nome}
          </option>
        ))}
      </select>
      <p>
        {pecasDe(m).length} peças saem do carro e ficam ao lado dele. Arraste cada uma para o lugar, na ordem de
        montagem.
      </p>
      <button onClick={comecar} disabled={esperando}>
        {esperando ? 'Carregando detalhes…' : 'Começar'}
      </button>
    </>
  )
}

/** Tempo da rodada, atualizado a cada meio segundo. */
function Relogio({ inicio }: { inicio: number }) {
  const [agora, setAgora] = useState(() => performance.now())
  useEffect(() => {
    const t = setInterval(() => setAgora(performance.now()), 500)
    return () => clearInterval(t)
  }, [])
  return <>{formatarTempo(Math.max(0, agora - inicio))}</>
}

function Montando() {
  const { sistema, colocadas, mensagem, erros, inicio, melhor, dica, comecar, configurar } = useMontagem()
  const m = montagemPorId.get(sistema)!
  const total = pecasDe(m).length
  const passo = m.passos.findIndex((p) => p.includes(proximas(m, colocadas)[0]))
  return (
    <>
      <div className="meta">{m.nome}</div>
      <p className="placar">
        {colocadas.length} de {total}
      </p>
      <p>
        Passo {passo + 1} de {m.passos.length} · tempo <Relogio key={inicio} inicio={inicio} /> · fora de ordem: {erros}
      </p>
      {melhor !== null && <p>Melhor tempo: {formatarTempo(melhor)}</p>}
      <p role="status" className="aviso">
        {mensagem}
      </p>
      <button onClick={dica}>Dica</button>
      <button onClick={comecar}>Recomeçar</button>
      <button onClick={configurar}>Escolher outro sistema</button>
    </>
  )
}

function Fim() {
  const { sistema, erros, duracao, melhor, recorde, comecar, configurar } = useMontagem()
  return (
    <>
      <p className="placar">Montado!</p>
      <p>
        {montagemPorId.get(sistema)!.nome}: {formatarTempo(duracao)}, {erros} fora de ordem.
      </p>
      {recorde ? <p className="aviso">Melhor tempo!</p> : melhor !== null && <p>Melhor tempo: {formatarTempo(melhor)}</p>}
      <button onClick={comecar}>Montar de novo</button>
      <button onClick={configurar}>Escolher outro sistema</button>
    </>
  )
}
