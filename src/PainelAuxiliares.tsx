/** Conteúdo do painel "Funcionamento — Auxiliares": carburador, ignição, partida e carga. */
import { circuitoPorId } from './circuitos'
import { useCircuitos } from './useCircuitos'
import { useMotor, RPM_MAX, RPM_MIN } from './useMotor'
import { useTransmissao } from './useTransmissao'
import {
  ABAS,
  CFG,
  LIMIAR_2,
  avanco,
  bendixEngrenado,
  borboletas,
  cilindroDoRotor,
  estadoPartida,
  platinadoAberto,
  rpmAlternador,
  rpmEquivalente,
  tensaoCarga,
} from './auxiliares'
import { useAuxiliares } from './useAuxiliares'
import { ORDEM_IGNICAO } from './motor'

const fmt = (v: number, d = 3) => v.toFixed(d).replace('.', ',')

export default function PainelAuxiliares() {
  const aba = useAuxiliares((s) => s.aba)
  const interior = useTransmissao((s) => s.interior)
  const { abrirAba, setInterior } = useTransmissao.getState()
  return (
    <section>
      <div className="par" role="tablist" aria-label="Auxiliares">
        {ABAS.map((a) => (
          <button key={a} role="tab" aria-selected={aba === a} aria-pressed={aba === a} onClick={() => abrirAba(a)}>
            {CFG.abas[a].nome}
          </button>
        ))}
      </div>
      {aba === 'carburador' && <Carburador />}
      {aba === 'ignicao' && <Ignicao />}
      {aba === 'partida' && <PartidaECarga />}
      <Estimativas />
      <label className="linha">
        <input type="checkbox" checked={interior} onChange={(ev) => setInterior(ev.target.checked)} />
        Carcaças transparentes (mostrar o interior)
      </label>
    </section>
  )
}

function Motor() {
  const girando = useMotor((s) => s.girando)
  const rpm = useMotor((s) => s.rpm)
  const { alternar, setRpm } = useMotor.getState()
  return (
    <>
      <button onClick={alternar} aria-pressed={girando}>
        {girando ? 'Parar motor' : 'Girar motor'}
      </button>
      <label>
        Motor: {rpm} rpm (demonstração)
        <input type="range" min={RPM_MIN} max={RPM_MAX} step={5} value={rpm} aria-label="Rotação do motor" onChange={(e) => setRpm(+e.target.value)} />
      </label>
    </>
  )
}

function Acelerador() {
  const acelerador = useAuxiliares((s) => s.acelerador)
  const { setAcelerador } = useAuxiliares.getState()
  return (
    <label>
      Acelerador: {Math.round(acelerador * 100)}%
      <input type="range" min={0} max={1} step={0.01} value={acelerador} aria-label="Acelerador" onChange={(e) => setAcelerador(+e.target.value)} />
    </label>
  )
}

function Carburador() {
  const acelerador = useAuxiliares((s) => s.acelerador)
  const afogador = useAuxiliares((s) => s.afogador)
  const jato = useAuxiliares((s) => s.bomba.jato > 0)
  const { setAfogador } = useAuxiliares.getState()
  const [b1, b2] = borboletas(acelerador)
  return (
    <>
      <p className="dica">Acelerador → borboleta do 1º estágio → (acima de {Math.round(LIMIAR_2 * 100)}%) borboleta do 2º. A boia e a agulha mantêm o nível da cuba.</p>
      <Acelerador />
      <label>
        Afogador: {Math.round(afogador * 100)}% puxado
        <input type="range" min={0} max={1} step={0.01} value={afogador} aria-label="Afogador" onChange={(e) => setAfogador(+e.target.value)} />
      </label>
      <Motor />
      <p>
        <b>1º estágio:</b> {fmt(b1, 1)}° · <b>2º estágio:</b> {b2 > 0 ? `${fmt(b2, 1)}°` : 'fechado'}
      </p>
      <p>
        <b>Bomba de aceleração:</b> {jato ? 'jato de álcool no 1º estágio' : 'pise rápido para ver o jato'}
      </p>
      <p className="aviso">O modelo do carburador do 89 não foi confirmado no manual (as figs. 329 e 330 mostram outros): forma estimada.</p>
    </>
  )
}

function Ignicao() {
  const angulo = useMotor((s) => s.angulo)
  const rpm = useMotor((s) => s.rpm)
  const girando = useMotor((s) => s.girando)
  const acelerador = useAuxiliares((s) => s.acelerador)
  const av = avanco(acelerador, rpmEquivalente(rpm, girando))
  const circuito = circuitoPorId.get(CFG.ligacoes.ignicao.circuito)!
  return (
    <>
      <p className="dica">O eixo gira a meia rotação do motor; o came abre o platinado e o rotor leva a faísca ao cabo. Ordem {ORDEM_IGNICAO.join('-')}.</p>
      <Motor />
      <Acelerador />
      <p>
        <b>Rotor no cabo do cilindro:</b> {cilindroDoRotor(angulo, av.centrifugo)} · <b>Platinado:</b> {platinadoAberto(angulo, av.total) ? 'aberto' : 'fechado'}
      </p>
      <p>
        <b>Avanço:</b> inicial {fmt(av.inicial)}° + centrífugo {fmt(av.centrifugo)}° + vácuo {fmt(av.vacuo)}°
      </p>
      {circuito.edicao_antiga && <p className="aviso">{circuito.edicao_antiga}</p>}
      <CircuitoDe qual="ignicao" />
    </>
  )
}

function PartidaECarga() {
  const girando = useMotor((s) => s.girando)
  const rpm = useMotor((s) => s.rpm)
  const partida = useAuxiliares((s) => s.partida)
  const { darPartida } = useAuxiliares.getState()
  const e = partida === null ? null : estadoPartida(partida)
  const texto = !e
    ? girando ? 'motor funcionando: Bendix recolhido' : 'em repouso: Bendix recolhido'
    : e.fase === 'engate' ? 'o solenoide empurra o Bendix até a cremalheira'
    : e.fase === 'giro' ? 'engrenado: o arranque gira o volante'
    : 'o motor pegou: o solenoide solta e o Bendix recua'
  return (
    <>
      <p className="dica">Chave → solenoide → garfo → Bendix → cremalheira do volante. Depois, a correia gira o alternador.</p>
      <button onClick={darPartida} disabled={girando || partida !== null}>
        Dar partida
      </button>
      <Motor />
      <p>
        <b>Partida:</b> {texto}
        {e && bendixEngrenado(e.solenoide) ? ' (pinhão na cremalheira)' : ''}
      </p>
      <p>
        <b>Alternador:</b> {fmt(rpmAlternador(rpmEquivalente(rpm, girando)), 0)} rpm pela correia (estimativa)
      </p>
      <CircuitoDe qual="partida" />
      <CircuitoDe qual="carga" />
    </>
  )
}

function CircuitoDe({ qual }: { qual: keyof typeof CFG.ligacoes }) {
  const c = circuitoPorId.get(CFG.ligacoes[qual].circuito)!
  return (
    <p>
      <button className="link" onClick={() => useCircuitos.getState().abrir(c.id)}>
        Circuito {c.id} — {c.nome}
      </button>
    </p>
  )
}

/** RPM, avanço e tensão: sempre à vista, com três casas e marcados como estimativa. */
function Estimativas() {
  const rpm = useMotor((s) => s.rpm)
  const girando = useMotor((s) => s.girando)
  const acelerador = useAuxiliares((s) => s.acelerador)
  const partindo = useAuxiliares((s) => s.partida !== null && !estadoPartida(s.partida).pegou)
  const equivalente = rpmEquivalente(rpm, girando)
  return (
    <>
      <h3>Estimativa didática</h3>
      <p>
        <b>RPM equivalente:</b> {fmt(equivalente)} rpm
      </p>
      <p>
        <b>Avanço total:</b> {fmt(avanco(acelerador, equivalente).total)}° antes do PMS
      </p>
      <p>
        <b>Tensão de carga:</b> {fmt(tensaoCarga(equivalente, partindo))} V
      </p>
      <p className="dica">
        A animação é lenta: cada rpm de demonstração vale {CFG.escala_rpm} rpm reais. Curvas de avanço e tensão supostas, não são dados do manual.
      </p>
    </>
  )
}
