/** Painel do modo "Circuitos", carregado sob demanda. */
import { useMemo, type ReactNode } from 'react'
import {
  AVISO_MANUAL,
  CONTROLES,
  circuitoPorId,
  circuitos,
  energizado,
  fusiveis,
  fusiveisAtivos,
  nomeComponente,
  passosDe,
  type Controle,
  type Estado,
} from './circuitos'
import { fios, legenda } from './CircuitosCamada'
import { useCircuitos } from './useCircuitos'

export function CircuitosPanel() {
  const id = useCircuitos((s) => s.circuito)
  const { fechar, escolher } = useCircuitos.getState()
  const c = id ? circuitoPorId.get(id) : undefined
  return (
    <aside className="painel peca circuitos">
      <button className="fechar" onClick={fechar} aria-label="Fechar">
        ×
      </button>
      <h2>{c ? `${c.id} — ${c.nome}` : 'Circuitos elétricos'}</h2>
      <p className="aviso">{AVISO_MANUAL}</p>
      {c ? (
        <>
          <button onClick={() => escolher(null)}>← Todos os circuitos</button>
          <Detalhe key={c.id} id={c.id} />
        </>
      ) : (
        <ul className="lista">
          {circuitos.map((x) => (
            <li key={x.id}>
              <button onClick={() => escolher(x.id)}>
                <b>{x.id}</b> {x.nome}
              </button>
            </li>
          ))}
        </ul>
      )}
    </aside>
  )
}

function Detalhe({ id }: { id: string }) {
  const c = circuitoPorId.get(id)!
  const estado = useCircuitos((s) => s.estado)
  const doCircuito = useMemo(() => fios.filter((f) => f.circuito === id), [id])
  const ativos = fusiveisAtivos(doCircuito, estado)
  const posicoes = [...new Set([...(c.fusiveis ?? []), ...ativos])].sort((a, b) => a - b)
  const vivo = (i: number) => doCircuito.some((f) => passosDe(c)[i] === c.trechos[f.cadeia][f.passo] && energizado(f, estado))
  return (
    <>
      {c.edicao_antiga && <p className="aviso">Edição antiga: {c.edicao_antiga}</p>}
      {c.simplificado && <p className="aviso">Circuito simplificado em relação ao desenho do manual.</p>}

      <h3>Interruptores</h3>
      <div className="interruptores">
        {CONTROLES[id].map((k) => (
          <Interruptor key={k} k={k} />
        ))}
      </div>

      <h3>Funcionamento (p. {c.pag})</h3>
      <p>{c.funcionamento}</p>
      {c.observacao && <p className="dica">{c.observacao}</p>}

      <h3>Fusíveis</h3>
      {posicoes.length ? (
        <ul className="fusiveis">
          {posicoes.map((n) => {
            const f = fusiveis.find((x) => x.pos === n)!
            return (
              <li key={n} className={ativos.includes(n) ? 'vivo' : undefined}>
                <b>{n}</b> {f.rotulo} — {f.amperes}
              </li>
            )
          })}
        </ul>
      ) : (
        <p>Este circuito não passa pela caixa de fusíveis no desenho do manual.</p>
      )}

      <h3>Fios</h3>
      <table className="fios">
        <thead>
          <tr>
            <th>Código</th>
            <th>De</th>
            <th>Para</th>
          </tr>
        </thead>
        <tbody>
          {passosDe(c).map((p, i) => (
            <tr key={i} className={vivo(i) ? 'vivo' : undefined}>
              <td>
                <span className="chip" style={{ background: legenda[p.fio].cor }} />
                {p.fio}
              </td>
              <td>{nomeComponente(p.de)}</td>
              <td>{nomeComponente(p.para)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <details>
        <summary>Legenda de cores dos fios</summary>
        <p className="dica">
          Os códigos são os do manual; as cores são deste simulador, para distinguir um código do outro. As peças "E"
          têm o ramal equivalente do lado direito.
        </p>
        <ul className="legenda">
          {Object.entries(legenda).map(([codigo, v]) => (
            <li key={codigo}>
              <span className="chip" style={{ background: v.cor }} />
              {codigo}
              {v.massa ? ' (massa)' : ''}
            </li>
          ))}
        </ul>
      </details>
    </>
  )
}

type Opcoes = { rotulo: string; opcoes?: [string, string][] }

const INTERRUPTORES: Record<Controle, Opcoes> = {
  ignicao: { rotulo: 'Chave de ignição', opcoes: [['desligada', 'Desligada'], ['ignicao', 'Ignição'], ['partida', 'Partida']] },
  motor: { rotulo: 'Motor funcionando' },
  luzes: { rotulo: 'Interruptor de luzes', opcoes: [['desligado', 'Desligado'], ['faroletes', 'Faroletes'], ['farois', 'Faróis']] },
  alta: { rotulo: 'Comutador de pé: luz alta' },
  seta: { rotulo: 'Seta', opcoes: [['esquerda', '← E'], ['desligada', 'Desligada'], ['direita', 'D →']] },
  freio: { rotulo: 'Pedal de freio' },
  re: { rotulo: 'Marcha à ré engatada' },
  buzina: { rotulo: 'Botão da buzina' },
  limpador: { rotulo: 'Limpador de para-brisa' },
  acendedor: { rotulo: 'Acendedor de cigarros' },
  porta: { rotulo: 'Porta aberta' },
  capo: { rotulo: 'Capô aberto' },
  portaMalas: { rotulo: 'Porta-malas aberto' },
}

function Interruptor({ k }: { k: Controle }) {
  const valor = useCircuitos((s) => s.estado[k])
  const mudar = useCircuitos((s) => s.mudar)
  const { rotulo, opcoes } = INTERRUPTORES[k]
  const por = (v: string | boolean) => mudar({ [k]: v } as Partial<Estado>)
  const botao = (v: string | boolean, texto: ReactNode, ligado: boolean) => (
    <button key={String(v)} aria-pressed={ligado} onClick={() => por(v)}>
      {texto}
    </button>
  )
  if (!opcoes) return <div className="interruptor">{botao(!valor, `${rotulo}: ${valor ? 'sim' : 'não'}`, !!valor)}</div>
  return (
    <div className="interruptor" role="group" aria-label={rotulo}>
      <span>{rotulo}</span>
      <div className="par">{opcoes.map(([v, texto]) => botao(v, texto, valor === v))}</div>
    </div>
  )
}
