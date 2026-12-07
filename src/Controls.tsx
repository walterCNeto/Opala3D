import type { Carroceria } from './carroceria'
import { CURSO_CORTE, type EixoCorte } from './corte'
import { sistemas } from './data'
import { corDe } from './scene'
import { CENARIOS, type Cenario } from './cenario'
import { useOficina } from './useOficina'
import { PainelMotor } from './PainelMotor'
import { PainelChassi } from './PainelChassi'
import { PainelInterior } from './PainelInterior'
import { useMontagem } from './useMontagem'
import { useStore } from './store'
import { useQuiz } from './useQuiz'
import { useCircuitos } from './useCircuitos'
import { useCarroceria } from './useCarroceria'
import { DICA_SEM_ABERTURAS, aberturas } from './aberturas'
import { CoberturaCatalogo } from './PainelCatalogoGm'
import { PainelLinhas } from './PainelLinhas'
import { useFixadores } from './useFixadores'
import { totalFixadores } from './fixadores'

export function Controls() {
  const s = useStore()
  const escondeFixadores = useFixadores((f) => f.esconder)
  const quiz = useQuiz((q) => q.fase !== 'fechado')
  const carroceria = useCarroceria()
  const oficina = useOficina()
  const propria = carroceria.atual === 'propria'
  const dica = propria ? undefined : DICA_SEM_ABERTURAS
  const tudoAberto = aberturas.every((a) => s.abertas[a.id])
  const montagem = useMontagem((m) => m.fase !== 'fechado')
  const circuitos = useCircuitos((c) => c.aberto)
  /** o quiz e a montagem começam fora do modo Circuitos */
  const semCircuitos = (abrir: () => void) => () => {
    useCircuitos.getState().fechar()
    abrir()
  }
  // na montagem os controles saem da frente: mexer no carro desfaria a bancada
  if (montagem)
    return (
      <aside className="painel controles">
        <h1>Opala Diplomata 1989</h1>
        <button className="foco" onClick={useMontagem.getState().fechar}>
          Sair da montagem
        </button>
        <p className="dica">Arraste as peças soltas até o lugar. Arraste o fundo para girar a câmera.</p>
      </aside>
    )
  return (
    <aside className="painel controles">
      <h1>Opala Diplomata 1989</h1>
      <button className="foco" onClick={quiz ? useQuiz.getState().fechar : semCircuitos(useQuiz.getState().abrir)}>
        {quiz ? 'Sair do quiz' : 'Quiz'}
      </button>
      <button className="foco" onClick={semCircuitos(useMontagem.getState().abrir)}>
        Monte o sistema
      </button>
      <button
        className="foco"
        disabled={quiz}
        onClick={() => (circuitos ? useCircuitos.getState().fechar() : useCircuitos.getState().abrir())}
      >
        {circuitos ? 'Sair dos circuitos' : 'Circuitos'}
      </button>

      <h3>Sistemas</h3>
      {sistemas.map((sis) => (
        <label key={sis.id} className="linha">
          <input type="checkbox" checked={s.visiveis[sis.id]} onChange={() => s.toggleSistema(sis.id)} />
          <span className="chip" style={{ background: corDe(sis.id) }} />
          {sis.nome}
        </label>
      ))}

      <label className="linha">
        <input type="checkbox" checked={escondeFixadores} onChange={(e) => useFixadores.getState().setEsconder(e.target.checked)} />
        Esconder fixadores ({totalFixadores})
      </label>

      <PainelLinhas />

      <CoberturaCatalogo />

      <h3>Cenário</h3>
      <select value={s.cenario} aria-label="Cenário" onChange={(e) => s.setCenario(e.target.value as Cenario)}>
        {CENARIOS.map((c) => (
          <option key={c.id} value={c.id}>
            {c.nome}
          </option>
        ))}
      </select>
      {s.cenario === 'oficina' && !oficina.partes && (
        <p className="dica">{oficina.falhou ? 'A oficina não carregou; fica o cenário simples.' : 'carregando a oficina…'}</p>
      )}

      <h3>Carroceria</h3>
      <select
        value={carroceria.atual ?? 'propria'}
        aria-label="Carroceria"
        onChange={(e) => s.setCarroceria(e.target.value as Carroceria)}
      >
        <option value="escaneada" disabled={!carroceria.temEscaneada}>
          Carroceria: escaneada{carroceria.temEscaneada === false ? ' (só na versão local)' : ''}
        </option>
        <option value="propria">Carroceria: própria</option>
      </select>

      <div className="par">
        <button disabled={!propria} title={dica} onClick={() => s.alternarAbertura('capo')}>
          {s.abertas.capo ? 'Fechar capô' : 'Abrir capô'}
        </button>
        <button disabled={!propria} title={dica} onClick={() => s.abrirTudo(!tudoAberto)}>
          {tudoAberto ? 'Fechar tudo' : 'Abrir tudo'}
        </button>
      </div>
      {carroceria.atual === 'escaneada' && <p className="dica">Aberturas: {DICA_SEM_ABERTURAS}.</p>}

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
        Raio-X (monobloco e assoalhos)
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

      <label className="linha">
        <input type="checkbox" checked={s.elevador} onChange={(e) => s.setElevador(e.target.checked)} />
        Elevador
      </label>

      <button onClick={s.verPorBaixo}>Ver por baixo</button>
      {s.avisoChao && (
        <div role="status">
          <p className="aviso">O carro está no chão: não dá para ver por baixo.</p>
          <button onClick={s.religarEVerPorBaixo}>Religar o elevador</button>
        </div>
      )}

      <PainelChassi />

      <PainelInterior />

      <PainelMotor />
    </aside>
  )
}
