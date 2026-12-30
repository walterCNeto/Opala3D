import { rpmEquivalente } from './auxiliares'
import { CICLO, CILINDROS, ORDEM_IGNICAO, faiscando, pressaoOleo, tempoCilindro } from './motor'
import { RPM_MAX, RPM_MIN, useMotor } from './useMotor'

const CLASSE = { explosão: 'explosao', escape: 'escape', admissão: 'admissao', compressão: 'compressao' }

export function PainelMotor() {
  const girando = useMotor((s) => s.girando)
  const rpm = useMotor((s) => s.rpm)
  const angulo = useMotor((s) => Math.round(s.angulo))
  const { alternar, setRpm, setAngulo } = useMotor.getState()
  return (
    <section className="motor">
      <h3>Motor 250</h3>
      <button onClick={alternar} aria-pressed={girando}>
        {girando ? 'Parar motor' : 'Girar motor'}
      </button>
      <label>
        Velocidade: {rpm} rpm (demonstração)
        <input type="range" min={RPM_MIN} max={RPM_MAX} step={5} value={rpm} onChange={(e) => setRpm(+e.target.value)} />
      </label>
      <label>
        Virabrequim: {angulo % CICLO}°
        <input type="range" min={0} max={CICLO - 1} value={angulo % CICLO} onChange={(e) => setAngulo(+e.target.value)} />
      </label>
      <ul className="cilindros" aria-label={`Tempo de cada cilindro, ordem de ignição ${ORDEM_IGNICAO.join('-')}`}>
        {CILINDROS.map((c) => (
          <Cilindro key={c} cil={c} />
        ))}
      </ul>
      <div>Ignição: {ORDEM_IGNICAO.join('-')}</div>
      <div>Pressão do óleo: {pressaoOleo(rpmEquivalente(rpm, girando)).toFixed(3)} kgf/cm² (estimativa didática)</div>
    </section>
  )
}

/** Só se redesenha quando o tempo ou a faísca do cilindro mudam. */
function Cilindro({ cil }: { cil: number }) {
  const tempo = useMotor((s) => tempoCilindro(s.angulo, cil))
  const faisca = useMotor((s) => faiscando(s.angulo, cil))
  return (
    <li className={faisca ? 'faisca' : CLASSE[tempo]}>
      <b>
        {cil}
        {faisca ? ' ⚡' : ''}
      </b>
      {tempo}
    </li>
  )
}
