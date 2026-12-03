import { CANTOS, VOLANTE_MAX, angulosRodas, limitesDe, setorDoVolante, type Canto } from './chassi'
import { useChassi } from './useChassi'

const NOMES: Record<Canto, string> = {
  de: 'dianteira E',
  dd: 'dianteira D',
  te: 'traseira E',
  td: 'traseira D',
}

const graus = (v: number) => `${Math.abs(v).toFixed(0)}°${v > 0 ? ' à esquerda' : v < 0 ? ' à direita' : ''}`

export function PainelChassi() {
  const { volante, cursos, lombada, setVolante, setCurso, passarLombada, zerar } = useChassi()
  const rodas = angulosRodas(setorDoVolante(volante))
  return (
    <>
      <section>
        <h3>Direção</h3>
        <label>
          Volante: {Math.round(volante)}°
          <input
            type="range"
            min={-VOLANTE_MAX}
            max={VOLANTE_MAX}
            step={5}
            value={volante}
            aria-label="Volante"
            onChange={(e) => setVolante(+e.target.value)}
          />
        </label>
        <p className="dica">
          Roda E {graus(rodas.e)} · roda D {graus(rodas.d)}. Também dá para arrastar o volante no 3D.
        </p>
      </section>
      <section>
        <h3>Suspensão</h3>
        {CANTOS.map((c) => (
          <label key={c}>
            Curso {NOMES[c]}: {cursos[c]} mm
            <input
              type="range"
              min={limitesDe(c)[0]}
              max={limitesDe(c)[1]}
              step={1}
              value={cursos[c]}
              aria-label={`Curso ${NOMES[c]}`}
              onChange={(e) => setCurso(c, +e.target.value)}
            />
          </label>
        ))}
        <div className="par">
          <button onClick={passarLombada} disabled={lombada !== null}>
            Passar numa lombada
          </button>
          <button onClick={zerar}>Centralizar</button>
        </div>
      </section>
    </>
  )
}
