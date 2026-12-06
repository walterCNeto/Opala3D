import { pecas } from './data'
import { PecaNoCatalogoGm } from './PainelCatalogoGm'
import { corDe } from './scene'
import { NOME_DO_TIPO, descricaoDoFixador, dimensoes, lerRosca, nomeDaRosca } from './fixadores'
import { useFixadores } from './useFixadores'
import { useStore } from './store'

const mm = (v: number) => `${(Math.round(v * 100) / 100).toLocaleString('pt-BR')} mm`

/** Painel do fixador clicado: tipo, medida, PN GM e a peça que ele prende. */
export function PainelFixador() {
  const sel = useFixadores((s) => s.selecionado)
  const peca = sel && pecas.find((p) => p.id === sel.peca)
  const ponto = peca?.pontos_fixacao?.[sel!.indice]
  if (!sel || !peca || !ponto) return null
  const dim = dimensoes(ponto.rosca, ponto.comprimento)
  const cotas: [string, string][] = []
  if (ponto.tipo === 'parafuso_sextavado') cotas.push(['Chave', mm(dim.chave)], ['Altura da cabeça', mm(dim.alturaCabeca)])
  if (ponto.tipo === 'parafuso_flangeado') cotas.push(['Chave', mm(dim.flange.chave)], ['Flange', mm(dim.flange.d)])
  if (ponto.tipo === 'porca') cotas.push(['Chave', mm(dim.chave)], ['Altura', mm(dim.alturaPorca)])
  if (ponto.tipo === 'porca_trava') cotas.push(['Chave', mm(dim.chave)], ['Altura', mm(dim.alturaPorcaTrava)])
  if (ponto.tipo === 'arruela_lisa') cotas.push(['Diâmetro', `${mm(dim.lisa.di)} × ${mm(dim.lisa.de)}`], ['Espessura', mm(dim.lisa.e)])
  if (ponto.tipo === 'arruela_pressao') cotas.push(['Diâmetro', `${mm(dim.pressao.di)} × ${mm(dim.pressao.de)}`], ['Espessura', mm(dim.pressao.e)])
  return (
    <aside className="painel peca">
      <button className="fechar" onClick={() => useFixadores.getState().selecionar(null)} aria-label="Fechar">
        ×
      </button>
      <h2>{descricaoDoFixador(ponto)}</h2>
      <div className="meta">
        <span className="chip" style={{ background: corDe(peca.sistema) }} />
        {peca.sistemaNome}
      </div>
      {ponto.estimado && <p className="aviso">Medida estimada: o catálogo não a traz para este item.</p>}
      <p>
        <b>Tipo:</b> {NOME_DO_TIPO[ponto.tipo]}
      </p>
      <p>
        <b>Rosca:</b> {nomeDaRosca(ponto.rosca, ponto.passo)} ({lerRosca(ponto.rosca)?.sistema === 'metrico' ? 'métrica ISO' : 'polegada'})
      </p>
      {ponto.comprimento !== undefined && (
        <p>
          <b>Comprimento:</b> {mm(ponto.comprimento)}
        </p>
      )}
      {cotas.map(([k, v]) => (
        <p key={k}>
          <b>{k}:</b> {v}
        </p>
      ))}
      <p>
        <b>Acabamento:</b> {ponto.acabamento === 'fosfatizado' ? 'fosfatizado' : 'zincado'}
      </p>
      <p>
        <b>Prende:</b>{' '}
        <button className="link" onClick={() => useStore.getState().selecionar(peca.id)}>
          {peca.nome}
        </button>
      </p>
      {ponto.pns?.length ? <PecaNoCatalogoGm pns={ponto.pns} /> : <p>Sem item no catálogo GM para o carro.</p>}
    </aside>
  )
}
