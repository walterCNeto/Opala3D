/** Conteúdo do painel "Funcionamento — Freios": força no pedal, falha de um circuito e a pressão estimada. */
import { CFG, CIRCUITOS, corDoFluido, estadoDosFreios, type Falha } from './freios'
import { useFreios } from './useFreios'
import { useTransmissao } from './useTransmissao'

const fmt = (v: number, d = 0) => v.toFixed(d).replace('.', ',')
const OPCOES: [Falha, string][] = [[null, 'Sem falha'], ['dianteiro', 'Falha no dianteiro'], ['traseiro', 'Falha no traseiro']]

export default function PainelFreios() {
  const controle = useFreios((s) => s.controle)
  const falha = useFreios((s) => s.falha)
  const interior = useTransmissao((s) => s.interior)
  const { setControle, setFalha } = useFreios.getState()
  const e = estadoDosFreios(controle, falha)
  return (
    <section>
      <p className="dica">Pedal → haste → servo-freio → cilindro-mestre → válvula → linhas → pinças e cilindros de roda.</p>
      <label>
        Força no pedal: {fmt(e.forca)} N
        <input type="range" min={0} max={1} step={0.01} value={controle} aria-label="Força no pedal do freio" onChange={(ev) => setControle(+ev.target.value)} />
      </label>
      <div className="par" role="group" aria-label="Falha de um circuito">
        {OPCOES.map(([f, nome]) => (
          <button key={nome} onClick={() => setFalha(f)} aria-pressed={falha === f}>
            {nome}
          </button>
        ))}
      </div>
      {falha && (
        <p className="aviso" role="alert">
          O {CFG.circuitos[falha].nome.toLowerCase()} vazou: só o outro pressuriza e o pedal desce mais.
        </p>
      )}
      <h3>Pressão (estimativa didática)</h3>
      {CIRCUITOS.map((c) => (
        <p key={c}>
          <span className="chip" style={{ background: corDoFluido(e.pressao[c], falha === c) }} /> <b>{CFG.circuitos[c].nome}:</b>{' '}
          {fmt(e.pressao[c], 3)} bar
        </p>
      ))}
      <p className="dica">Valores calculados com cotas supostas (pedal, servo e cilindro-mestre): não são dados do manual.</p>
      <p>
        <b>Curso do pedal:</b> {fmt(e.cursoPedal)} mm · <b>Haste:</b> {fmt(e.curso, 1)} mm
      </p>
      <p>
        <b>Pistões do cilindro-mestre:</b> primário {fmt(e.pistaoPrimario, 1)} mm, secundário {fmt(e.pistaoSecundario, 1)} mm
      </p>
      <p>
        <b>Pastilhas:</b> {e.avancoPastilha >= CFG.disco.avanco_pastilha ? 'apertando o disco' : `avanço ${fmt(e.avancoPastilha, 1)} mm`} ·{' '}
        <b>Sapatas:</b> {e.avancoLona >= CFG.tambor.avanco_lona ? 'abertas contra o tambor' : `avanço ${fmt(e.avancoLona, 1)} mm`}
      </p>
      <p className="dica">As folgas das pastilhas e das lonas estão ampliadas para o movimento aparecer.</p>
      <label className="linha">
        <input type="checkbox" checked={interior} onChange={(ev) => useTransmissao.getState().setInterior(ev.target.checked)} />
        Tambor, pinça e cilindros transparentes (mostrar o interior)
      </label>
    </section>
  )
}
