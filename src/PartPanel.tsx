import { useState } from 'react'
import { figuraPorId, figuras, itemDoCatalogo, pecas } from './data'
import { FiguraPeca, VisorItem } from './FiguraPeca'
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
      {/* key: trocar de peça fecha o visualizador aberto por um link */}
      <NoManual key={`manual-${p.id}`} refs={p.itens_ref ?? []} />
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

/** Um link por itens_ref, que abre a figura já filtrada no item. */
function NoManual({ refs }: { refs: string[] }) {
  const [aberto, setAberto] = useState<{ fig: string; item: number }>()
  const figura = aberto && figuraPorId.get(aberto.fig)
  return (
    <>
      {refs.map((ref) => {
        const i = itemDoCatalogo(ref, figuras)
        return (
          i && (
            <p key={ref}>
              <button className="link" onClick={() => setAberto(i)}>
                No manual: Fig. {i.fig} item {i.item} — {i.nome}
              </button>
            </p>
          )
        )
      })}
      {figura && <VisorItem figura={figura} item={aberto.item} fechar={() => setAberto(undefined)} />}
    </>
  )
}
