import { useEffect, useState } from 'react'
import { figuraPorId, figuras, itemDoCatalogo, pecas, type Peca } from './data'
import { FiguraPeca, VisorItem } from './FiguraPeca'
import { ListaItens } from './ListaItens'
import { corDe } from './scene'
import { useStore } from './store'
import { DICA_SEM_ABERTURAS, aberturaPorId } from './aberturas'
import { useCarroceria } from './useCarroceria'
import { circuitosDaPeca } from './circuitos'
import { useCircuitos } from './useCircuitos'
import { botoesDaPeca, CONJUNTOS, ETAPAS_CARROCERIA, ETAPA_DO_PAINEL, etapaEmCurso } from './transmissao'
import { PecaNoCatalogoGm } from './PainelCatalogoGm'
import { useTransmissao } from './useTransmissao'
import { PainelFixador } from './PainelFixador'
import { useFixadores } from './useFixadores'
import { alvoDoVidro, portaDoVidro, useVidros } from './useVidros'
import { useInterior, vidroLigado } from './useInterior'

export function PartPanel() {
  const id = useStore((s) => s.selecionada)
  const selecionar = useStore((s) => s.selecionar)
  const isolado = useStore((s) => s.isolado !== null)
  const p = pecas.find((x) => x.id === id)
  const fixador = useFixadores((s) => s.selecionado !== null)
  if (fixador) return <PainelFixador />
  // sem peça selecionada (painel fechado ou clique fora), o isolamento ainda precisa de saída
  if (!p)
    return isolado ? (
      <aside className="painel peca">
        <BotaoFoco />
      </aside>
    ) : null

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
      {p.estimado && (
        <p className="aviso">
          Forma estimada: {p.itens_ref?.length ? 'o manual identifica a peça, mas não dá as medidas.' : 'o manual não tem figura numerada desta peça.'}
        </p>
      )}
      {p.sistema === 'carroceria' && <Chapa p={p} />}
      <AvisoCorte />
      {p.id === 'monobloco' && <BotaoAbertura />}
      <BotaoFoco />
      <BotaoVidro id={p.id} />
      <PorDentro id={p.id} />
      {campos.map(([k, v]) =>
        v === undefined ? null : (
          <p key={k}>
            <b>{k}:</b> {v}
          </p>
        ),
      )}
      <PecaNoCatalogoGm key={`gm-${p.id}`} pns={p.pn_gm ?? []} />
      <NosCircuitos id={p.id} />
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

/** Painel da carroceria: como se prende e a espessura estimada da chapa. */
function Chapa({ p }: { p: Peca }) {
  const como = { soldado: 'soldado', aparafusado: 'aparafusado', articulado: 'articulado, preso por dobradiças' }[p.junta ?? 'soldado']
  return (
    <p className="aviso">
      <b>{como === 'soldado' ? 'Soldado' : como[0].toUpperCase() + como.slice(1)}:</b>{' '}
      {p.junta === 'soldado' ? 'só sai cortando os pontos de solda; na vista explodida ele apenas se afasta. ' : ''}
      Chapa de cerca de {p.espessura_mm} mm (estimada, o catálogo não dá a espessura).
    </p>
  )
}

/** Desmontar (vista explodida) e Funcionamento, para as peças da embreagem, do câmbio, do diferencial, dos freios e dos auxiliares. */
function PorDentro({ id }: { id: string }) {
  const c = botoesDaPeca(id)
  const desmontando = useTransmissao((s) => s.desmontando && s.desmontado === c)
  const funcionando = useTransmissao((s) => s.funcionamento === c)
  const t = useTransmissao((s) => (s.desmontado === 'carroceria' ? s.desmontagem : 0))
  if (!c) return null
  const { desmontar, montar, abrirFuncionamento, fecharFuncionamento } = useTransmissao.getState()
  const etapa = etapaEmCurso(t)
  return (
    <>
      <div className="par">
        <button className="foco" onClick={() => (desmontando ? montar() : desmontar(c, id))} aria-pressed={desmontando}
          title={`Abre ${CONJUNTOS[c].nome.toLowerCase()} ao longo de ${CONJUNTOS[c].eixo}`}>
          {desmontando ? 'Montar' : c === 'carroceria' ? 'Desmontar a carroceria' : 'Desmontar'}
        </button>
        {c !== 'carroceria' && (
          <button className="foco" onClick={() => (funcionando ? fecharFuncionamento() : abrirFuncionamento(c, id))} aria-pressed={funcionando}>
            {funcionando ? 'Fechar funcionamento' : 'Funcionamento'}
          </button>
        )}
      </div>
      {c === 'carroceria' && (
        <p className="dica" role="status">
          {etapa ? `Etapa ${etapa} de ${ETAPAS_CARROCERIA.length}: ${ETAPAS_CARROCERIA[etapa - 1]}.` : `Sai em ${ETAPAS_CARROCERIA.length} etapas: ${ETAPAS_CARROCERIA.join('; ').toLowerCase()}.`}
          {ETAPA_DO_PAINEL[id] ? ` Este painel sai na etapa ${ETAPA_DO_PAINEL[id]}.` : ''}
        </p>
      )}
    </>
  )
}

/** Vidros das portas e a máquina de vidro: baixa e sobe o vidro (a porta aberta também o baixa, no modo Abrir). */
function BotaoVidro({ id }: { id: string }) {
  const porta = portaDoVidro(id)
  const alvo = useVidros((s) => s.alvo)
  // inscrito na chave para o botão se atualizar quando ela muda
  const chave = useInterior((s) => s.chave)
  if (!porta || id.startsWith('quebra') || id.includes('fixo')) return null
  const baixo = alvoDoVidro(alvo, porta) === 1
  const corrente = chave === 'ignicao' || vidroLigado()
  return (
    <>
      <button className="foco" disabled={!corrente} onClick={() => useVidros.getState().alternar(porta, vidroLigado())} aria-pressed={baixo}>
        {baixo ? 'Subir o vidro' : 'Baixar o vidro'}
      </button>
      <p className="dica">O motor da porta move a máquina e o vidro desce para dentro dela; só funciona com a chave em ignição.</p>
    </>
  )
}

/** Os circuitos de que a peça participa; cada um abre o modo Circuitos. */
function NosCircuitos({ id }: { id: string }) {
  const lista = circuitosDaPeca(id)
  if (!lista.length) return null
  return (
    <section>
      <h3>Circuitos</h3>
      {lista.map((c) => (
        <p key={c.id}>
          <button className="link" onClick={() => useCircuitos.getState().abrir(c.id)}>
            {c.id} — {c.nome}
          </button>
        </p>
      ))}
    </section>
  )
}

/** Abrir/fechar a abertura clicada; na carroceria escaneada, de malha única, fica desativado. */
function BotaoAbertura() {
  const abertura = useStore((s) => (s.abertura ? aberturaPorId.get(s.abertura) : undefined))
  const aberta = useStore((s) => !!(s.abertura && s.abertas[s.abertura]))
  const alternar = useStore((s) => s.alternarAbertura)
  const escaneada = useCarroceria().atual === 'escaneada'
  if (escaneada)
    return (
      <>
        <button className="abrir" disabled title={DICA_SEM_ABERTURAS}>
          Abrir/fechar
        </button>
        <p className="aviso">Aberturas: {DICA_SEM_ABERTURAS}.</p>
      </>
    )
  if (!abertura) return <p>Clique no capô, na tampa do porta-malas ou numa porta para abrir (ou Alt+clique).</p>
  return (
    <>
      <p>
        <b>Abertura:</b> {abertura.nome}
      </p>
      <button className="abrir" onClick={() => alternar(abertura.id)} aria-pressed={aberta} title="Alt+clique">
        Abrir/fechar
      </button>
    </>
  )
}

function BotaoFoco() {
  const isolado = useStore((s) => s.isolado !== null)
  const isolar = useStore((s) => s.isolar)
  const mostrarTudo = useStore((s) => s.mostrarTudo)
  return (
    <button className="foco" onClick={isolado ? mostrarTudo : isolar} title={isolado ? 'Esc' : undefined}>
      {isolado ? 'Mostrar tudo' : 'Isolar'}
    </button>
  )
}

const DURACAO_AVISO = 5000 // ms

export function AvisoCorte() {
  const n = useStore((s) => s.avisoCorte)
  useEffect(() => {
    if (!n) return
    const t = setTimeout(() => useStore.setState({ avisoCorte: 0 }), DURACAO_AVISO)
    return () => clearTimeout(t)
  }, [n])
  return n ? (
    <p className="aviso" role="status">
      corte ajustado para mostrar a peça
    </p>
  ) : null
}

/** Um link por itens_ref, que abre a figura já filtrada no item. */
export function NoManual({ refs, rotulo = 'No manual' }: { refs: string[]; rotulo?: string }) {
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
                {rotulo}: Fig. {i.fig} item {i.item} — {i.nome}
              </button>
            </p>
          )
        )
      })}
      {figura && <VisorItem figura={figura} item={aberto.item} fechar={() => setAberto(undefined)} />}
    </>
  )
}
