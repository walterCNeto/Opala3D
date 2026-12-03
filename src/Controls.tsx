import { CURSO_CORTE, type EixoCorte } from './corte'
import { sistemas } from './data'
import { corDe } from './scene'
import { PainelMotor } from './PainelMotor'
import { useStore } from './store'

export function Controls() {
  const s = useStore()
  return (
    <aside className="painel controles">
      <h1>Opala Diplomata 1989</h1>

      <h3>Sistemas</h3>
      {sistemas.map((sis) => (
        <label key={sis.id} className="linha">
          <input type="checkbox" checked={s.visiveis[sis.id]} onChange={() => s.toggleSistema(sis.id)} />
          <span className="chip" style={{ background: corDe(sis.id) }} />
          {sis.nome}
        </label>
      ))}

      <h3>Explodir: {s.explodir.toFixed(2)}</h3>
      <input
        type="range"
        min={0}
        max={1}
        step={0.01}
        value={s.explodir}
        onChange={(e) => s.setExplodir(+e.target.value)}
      />

      <label className="linha">
        <input type="checkbox" checked={s.raioX} onChange={(e) => s.setRaioX(e.target.checked)} />
        Raio-X (monobloco e assoalho)
      </label>

      <label className="linha">
        <input type="checkbox" checked={s.corteAtivo} onChange={(e) => s.setCorteAtivo(e.target.checked)} />
        Plano de corte em {s.corteEixo}: {s.corteX.toFixed(2)} m
      </label>
      <input
        type="range"
        min={CURSO_CORTE[s.corteEixo][0]}
        max={CURSO_CORTE[s.corteEixo][1]}
        step={0.01}
        value={s.corteX}
        aria-label="Posição do plano de corte"
        onChange={(e) => s.setCorteX(+e.target.value)}
      />
      <select
        value={s.corteEixo}
        aria-label="Direção do corte"
        onChange={(e) => s.setCorteEixo(e.target.value as EixoCorte)}
      >
        <option value="x">Corte transversal (x)</option>
        <option value="z">Corte longitudinal (z)</option>
      </select>
      <label className="linha">
        <input type="checkbox" checked={s.secaoPreenchida} onChange={(e) => s.setSecaoPreenchida(e.target.checked)} />
        Seção preenchida
      </label>
      <label className="linha">
        <input type="checkbox" checked={s.poupaMoveis} onChange={(e) => s.setPoupaMoveis(e.target.checked)} />
        Corte poupa as peças móveis do motor
      </label>

      <PainelMotor />

      <button onClick={s.verPorBaixo}>Ver por baixo</button>
    </aside>
  )
}
