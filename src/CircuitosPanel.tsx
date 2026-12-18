/** Painel do modo "Circuitos", carregado sob demanda. */
import { useMemo, type ReactNode } from 'react'
import {
  AVISO_MANUAL,
  CONTROLES,
  circuitoPorId,
  circuitos,
  comAcessorios,
  disjuntores,
  energizado,
  fusiveis,
  fusiveisAtivos,
  nomeComponente,
  passosDe,
  type Controle,
  type Estado,
  vidrosComCorrente,
} from './circuitos'
import { fios, legenda } from './CircuitosCamada'
import { rpmEquivalente } from './auxiliares'
import { AMPERES_FUSIVEL, CIRCUITOS_DO_FUSIVEL, ROTULO_CHAVE, SEQUENCIA_PARTIDA, correntePorFusivel, correntesPorCircuito, tensaoEstimada } from './eletrica21'
import { useInterior } from './useInterior'
import { useMotor } from './useMotor'
import { useCircuitos } from './useCircuitos'
import { alvoDoVidro, useVidros } from './useVidros'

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
  const { alternarFusivel: queimar } = useCircuitos.getState()
  const alternarFusivel = (n: number) => {
    queimar(n)
    useInterior.setState({ caixaFusiveisAberta: true }) // a tampa abre para mostrar o filete derretido
  }
  const posicoes = [...new Set([...(c.fusiveis ?? []), ...(c.disjuntor ? [c.disjuntor] : []), ...ativos])].sort((a, b) => a - b)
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

      {CONTROLES[id].includes('ignicao') && <Partida />}
      <Eletricidade circuito={id} />

      {id === 'N' && <Vidros />}
      <h3>Funcionamento{c.pag ? ` (p. ${c.pag})` : ''}</h3>
      <p>{c.funcionamento}</p>
      {c.observacao && <p className="dica">{c.observacao}</p>}

      <h3>{c.disjuntor ? 'Disjuntor térmico' : 'Fusíveis'}</h3>
      {posicoes.length ? (
        <ul className="fusiveis">
          {posicoes.map((n) => {
            const f = [...fusiveis, ...disjuntores].find((x) => x.pos === n)!
            const termico = n === c.disjuntor
            const queimado = !!estado.queimados?.includes(n)
            return (
              <li key={n} className={ativos.includes(n) ? 'vivo' : undefined}>
                {!termico && <b>{n}</b>} {f.rotulo} — {f.amperes}
                {queimado && (termico ? ' — ABERTO' : ' — QUEIMADO')}{' '}
                <button aria-pressed={queimado} onClick={() => alternarFusivel(n)}>
                  {termico ? (queimado ? 'Rearmar' : 'Desarmar') : queimado ? 'Trocar' : 'Queimar'}
                </button>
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

/** Os quatro interruptores, para mover os vidros dentro do modo Circuitos. */
function Vidros() {
  const alvo = useVidros((s) => s.alvo)
  const corrente = vidrosComCorrente(useCircuitos((s) => s.estado))
  return (
    <div className="par">
      {['diant_e', 'diant_d', 'tras_e', 'tras_d'].map((p) => (
        <button key={p} disabled={!corrente} aria-pressed={alvoDoVidro(alvo, `porta_${p}`) === 1} onClick={() => useVidros.getState().alternar(`porta_${p}`, corrente)}>
          Vidro {p.startsWith('diant') ? 'dianteiro' : 'traseiro'} {p.endsWith('_e') ? 'E' : 'D'}
        </button>
      ))}
    </div>
  )
}

type Opcoes = { rotulo: string; opcoes?: [string, string][] }

const INTERRUPTORES: Record<Controle, Opcoes> = {
  ignicao: {
    rotulo: 'Chave de ignição',
    opcoes: [['desligada', ROTULO_CHAVE.desligada], ['acessorios', ROTULO_CHAVE.acessorios], ['ignicao', ROTULO_CHAVE.ignicao], ['partida', ROTULO_CHAVE.partida]],
  },
  motor: { rotulo: 'Motor funcionando' },
  luzes: { rotulo: 'Interruptor de luzes', opcoes: [['desligado', 'Desligado'], ['faroletes', 'Faroletes'], ['farois', 'Faróis']] },
  alta: { rotulo: 'Comutador de pé: luz alta' },
  seta: { rotulo: 'Seta', opcoes: [['esquerda', '← E'], ['desligada', 'Desligada'], ['direita', 'D →']] },
  freio: { rotulo: 'Pedal de freio' },
  re: { rotulo: 'Marcha à ré engatada' },
  buzina: { rotulo: 'Botão da buzina' },
  limpador: { rotulo: 'Limpador de para-brisa' },
  limpadorVel: { rotulo: 'Velocidade do limpador', opcoes: [['1', 'Vel. 1'], ['2', 'Vel. 2']] },
  lavador: { rotulo: 'Lavador (botão apertado)' },
  acendedor: { rotulo: 'Acendedor de cigarros' },
  porta: { rotulo: 'Porta aberta' },
  capo: { rotulo: 'Capô aberto' },
  portaMalas: { rotulo: 'Porta-malas aberto' },
}

function Interruptor({ k }: { k: Controle }) {
  const valor = useCircuitos((s) => (k === 'limpadorVel' ? String(s.estado.limpadorVel ?? 1) : s.estado[k]))
  const mudar = useCircuitos((s) => s.mudar)
  const { rotulo, opcoes } = INTERRUPTORES[k]
  const por = (v: string | boolean) => mudar({ [k]: k === 'limpadorVel' ? Number(v) : v } as Partial<Estado>)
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

/** A chave girando pela sequência até o motor pegar, e a tampa da caixa de fusíveis. */
function Partida() {
  const { darPartida } = useCircuitos.getState()
  const ignicao = useCircuitos((s) => s.estado.ignicao)
  const aberta = useInterior((s) => s.caixaFusiveisAberta)
  return (
    <>
      <h3>Chave e partida</h3>
      <p className="dica">
        Chave em <b>{ROTULO_CHAVE[ignicao]}</b>. A sequência acende, em ordem: acessórios, ignição (luzes-espia de óleo e de carga), partida
        (motor de partida girando o volante) e, com o motor funcionando, o alternador carregando.
      </p>
      <div className="interruptor">
        <button onClick={darPartida}>Girar a chave até o motor pegar</button>
      </div>
      <ol className="dica">
        {SEQUENCIA_PARTIDA.map((p, i) => (
          <li key={i}>{p.texto}</li>
        ))}
      </ol>
      <div className="interruptor">
        <button aria-pressed={aberta} onClick={() => useInterior.setState({ caixaFusiveisAberta: !aberta })}>
          Tampa da caixa de fusíveis: {aberta ? 'aberta' : 'fechada'}
        </button>
      </div>
    </>
  )
}

/** Corrente estimada do circuito, o fusível que protege cada carga e a tensão do sistema (tudo estimativa didática). */
function Eletricidade({ circuito }: { circuito: string }) {
  const estado = useCircuitos((s) => s.estado)
  const rpm = useMotor((s) => rpmEquivalente(s.rpm, s.girando))
  const c = correntesPorCircuito(estado).find((x) => x.circuito === circuito)
  const v = tensaoEstimada(estado, rpm)
  const porFusivel = correntePorFusivel(estado)
  return (
    <>
      <h3>Eletricidade (estimativa didática)</h3>
      <p>
        Tensão nos bornes da bateria: <b>{v.tensao.toFixed(3)} V</b> ({v.fonte === 'alternador' ? 'alternador carregando' : 'bateria'}); corrente total{' '}
        {v.corrente.toFixed(1)} A.
      </p>
      <p className="dica">
        Números típicos (lâmpadas e motores a 12 V), não medidos neste carro. Circuito {circuito}:{' '}
        <b>{c ? `${c.amperes.toFixed(1)} A` : '0,0 A'}</b>
        {c && c.fusiveis.length ? `, protegido pelo(s) fusível(is) ${c.fusiveis.map((n) => `${n} (${AMPERES_FUSIVEL[n - 1]} A, carga ${(porFusivel[n] ?? 0).toFixed(1)} A)`).join('; ')}` : ''}.
      </p>
      {c && (
        <ul className="fusiveis">
          {c.cargas.map((x, i) => (
            <li key={i}>
              {x.nome}: {x.amperes.toFixed(1)} A{x.fusivel !== undefined ? ` — fusível ${x.fusivel}` : ' — sem fusível da caixa'}
            </li>
          ))}
        </ul>
      )}
      {!comAcessorios(estado) && <p className="dica">Chave desligada: nada que passe pela chave tem corrente (faróis e buzina não dependem dela).</p>}
      {estado.queimados?.length ? (
        <p className="aviso">
          Fusíveis queimados: {estado.queimados.join(', ')}. Cada um só apaga os circuitos dele ({estado.queimados.map((n) => `${n}: ${(CIRCUITOS_DO_FUSIVEL[n] ?? []).join(', ')}`).join('; ')}).
        </p>
      ) : null}
    </>
  )
}
