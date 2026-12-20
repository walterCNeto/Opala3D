/**
 * Menu em barra de ícones com painéis flutuantes (lote UX1). Cada modo é um painel arrastável,
 * redimensionável, que se fixa, recolhe e fecha; abaixo de 768 px vira uma gaveta. O conteúdo de
 * cada painel é o de sempre: aqui só mora o contêiner.
 */
import { Suspense, lazy, useEffect, useMemo, useRef, useState, type PointerEvent as PE, type ReactNode } from 'react'
import { pecas } from '../data'
import { useStore } from '../store'
import { useQuiz } from '../useQuiz'
import { useMontagem } from '../useMontagem'
import { useCircuitos } from '../useCircuitos'
import { useTransmissao } from '../useTransmissao'
import { useFixadores } from '../useFixadores'
import { Controls } from '../Controls'
import { PartPanel } from '../PartPanel'
import { PainelInterior } from '../PainelInterior'
import { PainelLinhas } from '../PainelLinhas'
import { CoberturaCatalogo } from '../PainelCatalogoGm'
import { Icone } from './Icones'
import { buscarPecas } from './busca'
import { alternarModo, fecharModo, iniciarSincronia, tratarTecla } from './modos'
import {
  ALTURA_MIN, BARRA_H, MODOS, disposicao, encaixeDaGaveta, estreito, painelDaFrente, useLayout, type ModoId, type Retangulo,
} from './layout'
import './menu.css'

const QuizPanel = lazy(() => import('../QuizPanel').then((m) => ({ default: m.QuizPanel })))
const MontagemPanel = lazy(() => import('../MontagemPanel').then((m) => ({ default: m.MontagemPanel })))
const CircuitosPanel = lazy(() => import('../CircuitosPanel').then((m) => ({ default: m.CircuitosPanel })))
const PainelFuncionamento = lazy(() => import('../PainelFuncionamento'))

const Dica = ({ children }: { children: ReactNode }) => <p className="dica vazio">{children}</p>

function ConteudoPeca() {
  const quiz = useQuiz((s) => s.fase !== 'fechado')
  const montagem = useMontagem((s) => s.fase !== 'fechado')
  const circuitos = useCircuitos((s) => s.aberto)
  const comPeca = useStore((s) => !!(s.selecionada || s.isolado))
  const comFixador = useFixadores((s) => s.selecionado !== null)
  const temPeca = comPeca || comFixador
  if (quiz || montagem || circuitos) return <Dica>A peça fica de fora durante o quiz, a montagem e os circuitos.</Dica>
  return (
    <>
      {!temPeca && <Dica>Clique numa peça no 3D, ou busque pelo nome, id ou PN (tecla /).</Dica>}
      <PartPanel />
    </>
  )
}

function ConteudoFuncionamento() {
  const ativo = useTransmissao((s) => s.funcionamento !== null)
  const quiz = useQuiz((s) => s.fase !== 'fechado')
  const montagem = useMontagem((s) => s.fase !== 'fechado')
  if (quiz || montagem) return <Dica>Indisponível durante o quiz e a montagem.</Dica>
  if (!ativo) return <Dica>Selecione uma peça da embreagem, do câmbio, do diferencial, dos freios ou dos auxiliares e use o botão Funcionamento no painel da peça.</Dica>
  return <PainelFuncionamento />
}

/** Em cada modo, o painel que já existia, sem mudança. */
const CONTEUDO: Record<ModoId, () => ReactNode> = {
  peca: () => <ConteudoPeca />,
  funcionamento: () => <ConteudoFuncionamento />,
  circuitos: () => <CircuitosPanel />,
  interior: () => <PainelInterior />,
  linhas: () => <div className="painel-linhas"><PainelLinhas /></div>,
  catalogo: () => <CoberturaCatalogo />,
  quiz: () => <QuizPanel />,
  montagem: () => <MontagemPanel />,
  ajustes: () => <Controls />,
}

/** Arrasta com o ponteiro capturado (mouse, toque e caneta); devolve nada, limpa-se sozinho ao soltar. */
function arrastar(e: PE, aoMover: (dx: number, dy: number) => void, aoFim?: () => void) {
  const alvo = e.currentTarget as HTMLElement
  const x0 = e.clientX
  const y0 = e.clientY
  alvo.setPointerCapture(e.pointerId)
  const mover = (ev: globalThis.PointerEvent) => aoMover(ev.clientX - x0, ev.clientY - y0)
  const fim = () => {
    alvo.removeEventListener('pointermove', mover)
    alvo.removeEventListener('pointerup', fim)
    alvo.removeEventListener('pointercancel', fim)
    aoFim?.()
  }
  alvo.addEventListener('pointermove', mover)
  alvo.addEventListener('pointerup', fim)
  alvo.addEventListener('pointercancel', fim)
}

function Janela({ r, frente, gaveta }: { r: Retangulo; frente: boolean; gaveta: boolean }) {
  const modo = MODOS.find((m) => m.id === r.id)!
  const ref = useRef<HTMLElement>(null)
  /** altura ao vivo da gaveta durante o arrasto (antes de encaixar) */
  const [viva, setViva] = useState<number | null>(null)
  const L = useLayout.getState()

  const arrastarTitulo = (e: PE) => {
    if ((e.target as HTMLElement).closest('button') || e.button > 0) return
    L.trazer(r.id)
    const vp = useLayout.getState().viewport
    if (gaveta) {
      const h0 = r.h ?? 0
      arrastar(
        e,
        (_dx, dy) => setViva(Math.max(ALTURA_MIN, Math.min(vp.h - BARRA_H, h0 - dy))),
        () => {
          setViva((h) => {
            if (h !== null) useLayout.getState().setGaveta(encaixeDaGaveta(h, vp))
            return null
          })
        },
      )
    } else if (!r.fixado) arrastar(e, (dx, dy) => useLayout.getState().mover(r.id, r.x + dx, r.y + dy))
  }

  const redimensionar = (e: PE) => {
    e.stopPropagation()
    L.trazer(r.id)
    const caixa = ref.current!.getBoundingClientRect()
    arrastar(e, (dx, dy) => useLayout.getState().redimensionar(r.id, caixa.width + dx, caixa.height + dy))
  }

  const estilo: React.CSSProperties = gaveta
    ? { height: r.recolhido ? undefined : (viva ?? r.h ?? undefined), bottom: BARRA_H, zIndex: 20 + r.z }
    : { left: r.x, top: r.y, width: r.w, height: r.recolhido ? undefined : (r.h ?? undefined), zIndex: 10 + r.z }
  return (
    <section
      ref={ref}
      className={`janela${r.fixado ? ' fixada' : ''}${r.recolhido ? ' recolhida' : ''}${gaveta && !frente ? ' oculta' : ''}${frente ? ' frente' : ''}`}
      style={estilo}
      aria-label={modo.nome}
      onPointerDown={() => L.trazer(r.id)}
    >
      <header className="titulo" onPointerDown={arrastarTitulo} onDoubleClick={() => !gaveta && L.recolher(r.id)}>
        <span className="titulo-icone">
          <Icone nome={r.id} />
        </span>
        <b>{modo.nome}</b>
        <span className="botoes">
          {!gaveta && (
            <button title={r.fixado ? 'Soltar' : 'Fixar na lateral'} aria-pressed={r.fixado} aria-label={r.fixado ? 'Soltar painel' : 'Fixar painel na lateral'} onClick={() => L.fixar(r.id)}>
              <Icone nome="fixar" />
            </button>
          )}
          <button title={r.recolhido ? 'Expandir' : 'Recolher'} aria-pressed={r.recolhido} aria-label={r.recolhido ? 'Expandir painel' : 'Recolher painel'} onClick={() => L.recolher(r.id)}>
            <Icone nome="recolher" />
          </button>
          <button title="Fechar (Esc)" aria-label={`Fechar ${modo.nome}`} onClick={() => fecharModo(r.id)}>
            <Icone nome="fechar" />
          </button>
        </span>
      </header>
      {gaveta && <span className="alca" aria-hidden="true" />}
      <div className="corpo" hidden={r.recolhido}>
        <Suspense fallback={<Dica>carregando…</Dica>}>{CONTEUDO[r.id]()}</Suspense>
      </div>
      {!gaveta && !r.recolhido && <span className="canto" onPointerDown={redimensionar} aria-hidden="true" />}
    </section>
  )
}

/** Seleciona a peça e pede o enquadramento da câmera (o mesmo "ver no 3D" do catálogo). */
function Busca({ gaveta }: { gaveta: boolean }) {
  const { buscaAberta, buscaN } = useLayout()
  const [texto, setTexto] = useState('')
  const [i, setI] = useState(0)
  const campo = useRef<HTMLInputElement>(null)
  const quiz = useQuiz((s) => s.fase !== 'fechado')
  const montagem = useMontagem((s) => s.fase !== 'fechado')
  const travada = quiz || montagem
  const achados = useMemo(() => buscarPecas(texto, pecas), [texto])
  useEffect(() => {
    if (buscaAberta) campo.current?.focus()
  }, [buscaAberta, buscaN])
  if (!buscaAberta) return null
  const escolher = (id: string) => {
    useStore.getState().verNo3D([id])
    useLayout.getState().fecharBusca()
    setTexto('')
    setI(0)
  }
  return (
    <div className={`busca-flutuante${gaveta ? ' gaveta' : ''}`} role="search">
      <input
        ref={campo}
        type="search"
        value={texto}
        placeholder="Peça: nome, id ou PN"
        aria-label="Buscar peça por nome, id ou PN"
        disabled={travada}
        onChange={(e) => {
          setTexto(e.target.value)
          setI(0)
        }}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') (e.preventDefault(), setI((v) => Math.min(achados.length - 1, v + 1)))
          else if (e.key === 'ArrowUp') (e.preventDefault(), setI((v) => Math.max(0, v - 1)))
          else if (e.key === 'Enter' && achados[i]) escolher(achados[i].id)
        }}
      />
      {travada && <p className="dica">A busca fica desligada durante o quiz e a montagem.</p>}
      {!travada && texto.trim() && !achados.length && <p className="dica">Nenhuma peça encontrada.</p>}
      {achados.length > 0 && (
        <ul role="listbox" aria-label="Peças encontradas">
          {achados.map((a, n) => (
            <li key={a.id} role="option" aria-selected={n === i}>
              <button className={n === i ? 'sel' : undefined} onMouseEnter={() => setI(n)} onClick={() => escolher(a.id)}>
                <span>{a.nome}</span>
                <small>
                  {a.motivo === 'pn' ? `PN ${a.pn}` : a.id} · {a.sistemaNome}
                </small>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function Barra() {
  const paineis = useLayout((s) => s.paineis)
  const buscaAberta = useLayout((s) => s.buscaAberta)
  const frente = painelDaFrente(paineis)
  return (
    <nav className="barra" aria-label="Modos">
      <button
        data-dica="Buscar peça  [ / ]"
        aria-label="Buscar peça"
        aria-keyshortcuts="/"
        aria-pressed={buscaAberta}
        onClick={() => (buscaAberta ? useLayout.getState().fecharBusca() : useLayout.getState().abrirBusca())}
      >
        <Icone nome="busca" />
      </button>
      <span className="separador" />
      {MODOS.map((m) => (
        <button
          key={m.id}
          data-dica={`${m.nome}  [ ${m.tecla} ]`}
          aria-label={m.nome}
          aria-keyshortcuts={m.tecla}
          aria-pressed={paineis[m.id].aberto}
          className={frente === m.id ? 'frente' : undefined}
          onClick={() => alternarModo(m.id)}
        >
          <Icone nome={m.id} />
        </button>
      ))}
    </nav>
  )
}

const editavel = (t: EventTarget | null) => {
  const el = t as HTMLElement | null
  return !!el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable)
}

export function Menu() {
  // a posição e o tamanho salvos entram antes da primeira pintura
  useState(() => {
    useLayout.getState().setViewport({ w: window.innerWidth, h: window.innerHeight })
    useLayout.getState().restaurar()
  })
  const paineis = useLayout((s) => s.paineis)
  const vp = useLayout((s) => s.viewport)
  const gaveta = useLayout((s) => s.gaveta)
  const modoGaveta = estreito(vp)
  const frente = painelDaFrente(paineis)
  const retangulos = useMemo(() => disposicao(paineis, vp, gaveta), [paineis, vp, gaveta])

  useEffect(() => {
    const tamanho = () => useLayout.getState().setViewport({ w: window.innerWidth, h: window.innerHeight })
    window.addEventListener('resize', tamanho)
    const fimSincronia = iniciarSincronia()
    // registrado antes do Esc do App (efeito de filho roda primeiro): se o Esc fechou um painel, o App deixa o isolamento em paz
    const tecla = (e: KeyboardEvent) => {
      if (e.defaultPrevented) return
      const tratou = tratarTecla({
        key: e.key,
        ctrlKey: e.ctrlKey,
        metaKey: e.metaKey,
        altKey: e.altKey,
        alvoEditavel: editavel(e.target),
        dialogoAberto: !!document.querySelector('dialog[open]'),
      })
      if (tratou) e.preventDefault()
    }
    window.addEventListener('keydown', tecla)
    return () => {
      window.removeEventListener('resize', tamanho)
      window.removeEventListener('keydown', tecla)
      fimSincronia()
    }
  }, [])

  return (
    <div className={`menu${modoGaveta ? ' estreito' : ''}`}>
      <Barra />
      <Busca gaveta={modoGaveta} />
      {retangulos.map((r) => (
        <Janela key={r.id} r={r} frente={r.id === frente} gaveta={modoGaveta} />
      ))}
    </div>
  )
}

