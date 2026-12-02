import { figuraPorId, pecas } from './data'
import { FiguraPeca } from './FiguraPeca'
import { ListaItens } from './ListaItens'
import { corDe } from './scene'
import { useStore } from './store'

export function PartPanel() {
  const id = useStore((s) => s.selecionada)
  const selecionar = useStore((s) => s.selecionar)
  const p = pecas.find((x) => x.id === id)
  if (!p) return null

  const fig = p.ref_fig ? figuraPorId.get(p.ref_fig) : undefined
  const campos: [string, string | number | undefined][] = [
    ['Código GM', p.codigo_gm],
    ['Função', p.funcao],
    ['Torque', p.torque_nm !== undefined ? `${p.torque_nm} N·m` : undefined],
    ['Manutenção', p.manutencao],
  ]

  return (
    <aside className="painel peca">
      <button className="fechar" onClick={() => selecionar(null)} aria-label="Fechar">
        ×
      </button>
      <h2>{p.nome}</h2>
      <div className="meta">
        <code>{p.id}</code>
        <span className="chip" style={{ background: corDe(p.sistema) }} />
        {p.sistemaNome}
      </div>
      {campos.map(([k, v]) =>
        v === undefined ? null : (
          <p key={k}>
            <b>{k}:</b> {v}
          </p>
        ),
      )}
      {p.ref_fig && (
        <section>
          <h3>
            Fig. {p.ref_fig}
            {fig ? ` — ${fig.titulo}` : ''}
          </h3>
          {!fig && <p className="aviso">Figura não encontrada no catálogo.</p>}
          {/* key: trocar de peça fecha o visualizador e limpa a busca */}
          <FiguraPeca key={`img-${p.id}`} refFig={p.ref_fig} figura={fig} />
          {fig && <ListaItens key={`itens-${p.id}`} figura={fig} />}
        </section>
      )}
    </aside>
  )
}
