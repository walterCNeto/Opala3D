/** Painel "Funcionamento": embreagem, câmbio, diferencial, freios e auxiliares do motor. Só é baixado quando é aberto. */
import { useRef, type PointerEvent } from 'react'
import { useChassi } from './useChassi'
import { RPM_MAX, RPM_MIN, useMotor } from './useMotor'
import { VOLANTE_MAX } from './chassi'
import { CONJUNTOS, MARCHAS, POSICOES_H, acoplamento, curvaDoVolante, marchaDaPosicao, relacaoMarcha, relacaoTotal, rotacaoSaida,
  rotacaoSemiarvores, flexao, type Marcha } from './transmissao'
import { useTransmissao } from './useTransmissao'
import PainelFreios from './PainelFreios'
import { ehFreio } from './freios'
import PainelAuxiliares from './PainelAuxiliares'
import { ehAux } from './auxiliares'

const fmt = (v: number, d = 0) => v.toFixed(d).replace('.', ',')
const nomeMarcha = (m: Marcha) => (m === 'N' ? 'ponto morto' : m === 'R' ? 'ré' : `${m}ª`)

export default function PainelFuncionamento() {
  const c = useTransmissao((s) => s.funcionamento)
  const fechar = useTransmissao((s) => s.fecharFuncionamento)
  if (!c) return null
  return (
    <aside className="painel funcionamento" aria-label="Funcionamento">
      <button className="fechar" onClick={fechar} aria-label="Fechar">
        ×
      </button>
      <h2>Funcionamento — {ehFreio(c) ? 'Freios' : ehAux(c) ? 'Auxiliares' : CONJUNTOS[c].nome}</h2>
      {ehFreio(c) && <PainelFreios />}
      {ehAux(c) && <PainelAuxiliares />}
      {c === 'embreagem' && <Embreagem />}
      {c === 'cambio' && <Cambio />}
      {c === 'diferencial' && <Diferencial />}
    </aside>
  )
}

function Pedal() {
  const pedal = useTransmissao((s) => s.pedal)
  const setPedal = useTransmissao((s) => s.setPedal)
  return (
    <label>
      Pedal da embreagem: {Math.round(pedal * 100)}%
      <input type="range" min={0} max={1} step={0.01} value={pedal} aria-label="Pedal da embreagem" onChange={(e) => setPedal(+e.target.value)} />
    </label>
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
        <input type="range" min={RPM_MIN} max={RPM_MAX} step={5} value={rpm} onChange={(e) => setRpm(+e.target.value)} />
      </label>
    </>
  )
}

function Embreagem() {
  const pedal = useTransmissao((s) => s.pedal)
  const rpm = useMotor((s) => s.rpm)
  const acopla = acoplamento(pedal)
  const estado = acopla >= 1 ? 'engatada: o disco está preso ao volante' : acopla > 0 ? 'patinando' : 'acionada: o disco está livre'
  return (
    <section>
      <p className="dica">
        Pedal → cabo → garfo → rolamento de encosto → pontas da mola de diafragma → o aro recua e solta o disco de pressão.
      </p>
      <Pedal />
      <Motor />
      <p>
        <b>Embreagem:</b> {estado}
      </p>
      <p>
        <b>Avanço dos dedos:</b> {fmt(flexao(pedal), 1)} mm · <b>Motor:</b> {rpm} rpm · <b>Eixo piloto:</b> {fmt(rpm * acopla)} rpm
      </p>
    </section>
  )
}

const LARGURA = 180
const ALTURA = 130
const colX = (col: number) => 30 + col * 60
const linY = (lin: number) => 65 - lin * 45
const deCoord = (x: number, y: number) => ({ col: Math.min(2, Math.max(0, (x - 30) / 60)), lin: Math.min(1, Math.max(-1, (65 - y) / 45)) })

function Cambio() {
  const pedal = useTransmissao((s) => s.pedal)
  const alavanca = useTransmissao((s) => s.alavanca)
  const aviso = useTransmissao((s) => s.aviso)
  const interior = useTransmissao((s) => s.interior)
  const { pedirMarcha, arrastarAlavanca, setInterior } = useTransmissao.getState()
  const rpm = useMotor((s) => s.rpm)
  const marcha = marchaDaPosicao(alavanca)
  const entrada = rpm * acoplamento(pedal)
  const rel = relacaoMarcha(marcha)
  const arrastando = useRef(false)
  const svg = useRef<SVGSVGElement>(null)

  const ponto = (e: PointerEvent) => {
    const r = svg.current!.getBoundingClientRect()
    return deCoord(((e.clientX - r.left) / r.width) * LARGURA, ((e.clientY - r.top) / r.height) * ALTURA)
  }
  const soltar = (e: PointerEvent) => {
    if (!arrastando.current) return
    arrastando.current = false
    e.currentTarget.releasePointerCapture(e.pointerId)
    const { col, lin } = useTransmissao.getState().alavanca
    // encaixa na posição mais próxima
    const perto = MARCHAS.map((m) => ({ m, d: Math.hypot(POSICOES_H[m].col - col, POSICOES_H[m].lin - lin) })).sort((a, b) => a.d - b.d)[0]
    pedirMarcha(perto.d < 0.6 ? perto.m : 'N')
  }

  return (
    <section>
      <Pedal />
      <Motor />
      <h3>Alavanca</h3>
      <svg
        ref={svg}
        className="padrao-h"
        viewBox={`0 0 ${LARGURA} ${ALTURA}`}
        role="group"
        aria-label="Padrão em H da alavanca de câmbio"
        onPointerMove={(e) => arrastando.current && arrastarAlavanca(ponto(e))}
        onPointerUp={soltar}
        onPointerCancel={soltar}
      >
        <path d={`M${colX(0)} ${linY(1)} V${linY(-1)} M${colX(1)} ${linY(1)} V${linY(-1)} M${colX(2)} ${linY(1)} V${linY(0)} M${colX(0)} ${linY(0)} H${colX(2)}`} />
        {(['1', '2', '3', '4', 'R'] as Marcha[]).map((m) => (
          <g key={m} className={marcha === m ? 'ativa' : ''} onClick={() => pedirMarcha(m)} role="button" aria-label={`Engatar ${nomeMarcha(m)}`}>
            <circle cx={colX(POSICOES_H[m].col)} cy={linY(POSICOES_H[m].lin)} r={11} />
            <text x={colX(POSICOES_H[m].col)} y={linY(POSICOES_H[m].lin) + 4}>
              {m}
            </text>
          </g>
        ))}
        <g className={marcha === 'N' ? 'ativa' : ''} onClick={() => pedirMarcha('N')} role="button" aria-label="Ponto morto">
          <text x={colX(1) + 20} y={linY(0) - 5}>
            N
          </text>
        </g>
        <circle
          className="manopla"
          cx={colX(alavanca.col)}
          cy={linY(alavanca.lin)}
          r={7}
          onPointerDown={(e) => {
            arrastando.current = true
            e.currentTarget.setPointerCapture(e.pointerId)
          }}
        />
      </svg>
      <p className="dica">Clique numa marcha ou arraste a manopla. Só engata com a embreagem acionada.</p>
      {aviso && (
        <p className="aviso" role="alert">
          {aviso}
        </p>
      )}
      <p>
        <b>Marcha:</b> {nomeMarcha(marcha)}
        {rel !== null && ` · relação ${fmt(rel, 2)}:1`}
      </p>
      <p>
        <b>Entrada:</b> {fmt(entrada)} rpm · <b>Saída:</b> {rel === null ? '0 (ponto morto)' : `${fmt(rotacaoSaida(entrada, marcha))} rpm`}
        {relacaoTotal(marcha) !== null && ` · motor/roda ${fmt(relacaoTotal(marcha)!, 2)}:1 com o diferencial`}
      </p>
      <label className="linha">
        <input type="checkbox" checked={interior} onChange={(e) => setInterior(e.target.checked)} />
        Caixa transparente (mostrar o interior)
      </label>
    </section>
  )
}

function Diferencial() {
  const volante = useChassi((s) => s.volante)
  const setVolante = useChassi((s) => s.setVolante)
  const gira = useTransmissao((s) => s.cardanGira)
  const rpmCardan = useTransmissao((s) => s.rpmCardan)
  const interior = useTransmissao((s) => s.interior)
  const { setCardan, setInterior } = useTransmissao.getState()
  const { e, d, media } = rotacaoSemiarvores(rpmCardan, volante)
  const { raio } = curvaDoVolante(volante)
  return (
    <section>
      <p className="dica">Cardã → pinhão → coroa → caixa → satélites e planetárias → semiárvores.</p>
      <button onClick={() => setCardan(!gira)} aria-pressed={gira}>
        {gira ? 'Parar o cardã' : 'Girar o cardã'}
      </button>
      <label>
        Cardã: {rpmCardan} rpm
        <input type="range" min={10} max={200} step={5} value={rpmCardan} aria-label="Rotação do cardã" onChange={(ev) => setCardan(gira, +ev.target.value)} />
      </label>
      <label>
        Esterço (volante): {Math.round(volante)}°
        <input type="range" min={-VOLANTE_MAX} max={VOLANTE_MAX} step={5} value={volante} aria-label="Volante" onChange={(ev) => setVolante(+ev.target.value)} />
      </label>
      <p className="dica">
        {Number.isFinite(raio) ? `Curva de ${fmt(raio / 1000, 1)} m de raio: a roda de dentro gira menos e os satélites giram.` : 'Em reta as duas rodas giram igual e os satélites só acompanham a caixa.'}
      </p>
      <p>
        <b>Coroa:</b> {fmt(media, 1)} rpm (cardã ÷ 2,73)
      </p>
      <p>
        <b>Roda E:</b> {fmt(e, 1)} rpm · <b>Roda D:</b> {fmt(d, 1)} rpm
      </p>
      <p>
        <b>Satélites:</b> {Math.abs(e - d) < 0.05 ? 'parados na caixa' : `giram ${fmt((Math.abs(e - d) * 1.6) / 2, 1)} rpm`}
      </p>
      <label className="linha">
        <input type="checkbox" checked={interior} onChange={(ev) => setInterior(ev.target.checked)} />
        Carcaça transparente (mostrar o interior)
      </label>
    </section>
  )
}
