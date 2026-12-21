import { useEffect, useMemo, useState } from 'react'
import { useStore } from './store'
import { SISTEMAS_LINHA, TERMOSTATO, aberturaTermostato, avisosDeRaio, curvaDe, linhaPorId, linhas, nomeDoSistema, pnsDasLinhas, resumoPorSistema, rotuloDaPonta } from './linhas'
import { simulacao, useLinhas } from './useLinhas'
import { useMotor } from './useMotor'
import { circuitoDoArrefecimento } from './mecanica20'

const metros = (mm: number) => (mm / 1000).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** Controles das linhas: camada, "só o sistema X", compressor e temperatura estimada; e os dados da linha escolhida. */
export function PainelLinhas() {
  const { ligado, so, compressor, selecionada, visiveis } = useLinhas()
  const set = useLinhas.getState()
  const resumo = useMemo(() => resumoPorSistema(), [])
  const avisos = useMemo(() => avisosDeRaio(), [])
  const total = useMemo(() => resumo.reduce((n, r) => n + r.comprimentoMm, 0), [resumo])
  const explodido = useStore((s) => s.explodir > 0.02)
  const [temperatura, setTemperatura] = useState(simulacao.temperatura)
  useEffect(() => {
    const t = setInterval(() => setTemperatura(simulacao.temperatura), 400)
    return () => clearInterval(t)
  }, [])
  const linha = selecionada ? linhaPorId.get(selecionada) : undefined
  const analise = useMemo(() => (linha ? curvaDe(linha) : undefined), [linha])
  const abertura = aberturaTermostato(temperatura)
  return (
    <>
      <h3>Linhas</h3>
      <label className="linha">
        <input type="checkbox" checked={ligado} onChange={(e) => set.setLigado(e.target.checked)} />
        Tubos, mangueiras, cabos e chicote ({linhas.length}; {metros(total)} m)
      </label>
      {ligado && explodido && <p className="dica">Com a vista explodida as linhas somem: elas não acompanham as peças.</p>}
      {ligado && (
        <>
          <div className="par" role="group" aria-label="Mostrar só o sistema">
            <button disabled={!so} onClick={() => set.setSo(null)}>
              Todos
            </button>
          </div>
          <div className="sistemas-linhas">
            {SISTEMAS_LINHA.map((s) => (
              <button key={s.id} aria-pressed={so === s.id} className={so === s.id ? 'foco' : undefined} onClick={() => set.setSo(so === s.id ? null : s.id)}>
                {so === s.id ? '✓ ' : 'Só '}
                {s.nome} ({resumo.find((r) => r.sistema === s.id)!.linhas})
              </button>
            ))}
          </div>
          <label className="linha">
            <input type="checkbox" checked={compressor} onChange={(e) => set.setCompressor(e.target.checked)} />
            Compressor do ar-condicionado ligado
          </label>
          <p className="dica">
            Líquido de arrefecimento: {temperatura.toFixed(0)} °C (estimado; tempo 12× mais rápido). Termostato {abertura <= 0 ? 'fechado' : `aberto ${(100 * abertura).toFixed(0)} %`} (abre
            em {TERMOSTATO.abre} °C): o líquido anda no circuito {{ curto: 'curto, pelo by-pass do cabeçote', misto: 'misto', radiador: 'longo, pelo radiador' }[circuitoDoArrefecimento(temperatura)]}.
            {compressor ? ' A/C ligado: a embreagem acopla e o fluido circula nas linhas do ar-condicionado (com o motor girando).' : ''} No A/C deste carro o líquido
            passa do condensador pelo tubo de orifício (antes do evaporador) e o gás da sucção atravessa o acumulador, entre o evaporador e o compressor. Ligue o motor para ver o fluxo; freio, direção, acelerador e circuitos também o animam.
          </p>
          <p className="dica">
            À vista: {visiveis.size} de {linhas.length}.{' '}
            {avisos.length ? `Raio mínimo de curva não cabe em ${avisos.length} linhas: ${avisos.map((a) => a.linha).join(', ')}.` : 'Todas respeitam o raio mínimo.'}
          </p>
          {linha && analise && (
            <div className="gm">
              <p>
                <b>{linha.nome}</b>
              </p>
              <p>
                {nomeDoSistema(linha.sistema)} · {linha.tipo.replace('_', ' ')} · Ø {linha.diametro_mm} mm · {metros(analise.getLength())} m
              </p>
              <p>
                {linha.material ?? '—'} · raio mínimo {linha.raio_min_mm} mm
              </p>
              <p>
                {rotuloDaPonta(linha.origem)} → {rotuloDaPonta(linha.destino)}
                {linha.estimado && ' · traçado estimado'}
              </p>
              {linha.pn_gm.length > 0 && <p>PN GM: {linha.pn_gm.join(', ')}</p>}
              <button onClick={() => set.selecionar(null)}>Fechar</button>
            </div>
          )}
        </>
      )}
    </>
  )
}
