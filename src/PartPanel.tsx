import { figuraPorId, pecas } from './data'
import { corDe } from './scene'
import { useStore } from './store'

export function PartPanel() {
  const id = useStore((s) => s.selecionada)
  const selecionar = useStore((s) => s.selecionar)
  const p = pecas.find((x) => x.id === id)
  if (!p) return null

  const fig = p.ref_fig ? figuraPorId.get(p.ref_fig) : undefined
  const itens = fig?.itens.filter((i) => i.classe === 'peca') ?? []
  const fixadores = fig?.itens.filter((i) => i.classe === 'fixador_vedacao') ?? []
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
          {fig && (
            <>
              <ol className="itens">
                {itens.map((i) => (
                  <li key={i.id} value={i.item} className={i.revisar ? 'revisar' : undefined}>
                    {i.nome}
                  </li>
                ))}
              </ol>
              {fig.itens_faltando && fig.itens_faltando.length > 0 && (
                <p className="aviso">Itens sem leitura: {fig.itens_faltando.join(', ')}</p>
              )}
              {fixadores.length > 0 && (
                <details>
                  <summary>ver fixadores ({fixadores.length})</summary>
                  <ol className="itens">
                    {fixadores.map((i) => (
                      <li key={i.id} value={i.item} className={i.revisar ? 'revisar' : undefined}>
                        {i.nome}
                      </li>
                    ))}
                  </ol>
                </details>
              )}
            </>
          )}
        </section>
      )}
    </aside>
  )
}
