/**
 * Transmissão por dentro: funções puras da embreagem, do câmbio de 4 marchas e do diferencial.
 * Cotas e contagem de dentes vêm de data/transmissao.json (as mesmas do CAD em pecas_cad/); as relações
 * de marcha, de parts.json. Ângulos em radianos, em torno do eixo de cada corpo (positivo = o sentido
 * de +x; na coroa e nas planetárias, o de +z). Comprimentos em mm; as poses saem em metros, no
 * referencial do carro (x frente, y cima, z direita).
 */
import { Matrix4, Vector3 } from 'three'
import cfgJson from '../data/transmissao.json'
import { ligacao, angulosRodas, setorDoVolante } from './chassi'
import { CONJUNTOS_FREIO, ehRoda, espelharDeslocamento, type ConjuntoFreio } from './freios'
import { CONJUNTOS_AUX, CONJUNTOS_AUXILIARES, idsDoConjunto, type ConjuntoAux } from './auxiliares'
import { figuras, itemDoCatalogo, pecas, rawVeiculo, type Peca } from './data'

const MM = 1 / 1000
const RAD = Math.PI / 180
export const CFG = cfgJson
const EMB = CFG.embreagem
const CAM = CFG.cambio
const DIF = CFG.diferencial
export const EIXO_Y = CFG.eixo.y

export const limitar = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v))

// ---------------------------------------------------------------- relações

export type Marcha = '1' | '2' | '3' | '4' | 'R' | 'N'
export const MARCHAS: Marcha[] = ['1', '2', '3', '4', 'R', 'N']
const REL = rawVeiculo.cambio.manual_4m
export const RELACAO_RE = rawVeiculo.cambio.re_4m
export const RELACAO_DIF = rawVeiculo.diferencial.manual

/** Relação da caixa (rotação de entrada / de saída); null em ponto morto. */
export function relacaoMarcha(m: Marcha): number | null {
  if (m === 'N') return null
  return m === 'R' ? RELACAO_RE : REL[Number(m) - 1]
}

/** Câmbio × diferencial: voltas do motor por volta das rodas (em linha reta). */
export function relacaoTotal(m: Marcha): number | null {
  const r = relacaoMarcha(m)
  return r === null ? null : r * RELACAO_DIF
}

const D = CAM.dentes
/** Dentes: piloto, entrada do secundário, (saída, secundário) de cada marcha e da ré, intermediária. */
export const DENTES = {
  piloto: D.piloto,
  secEntrada: D.sec_entrada,
  saida: { 1: D.g1[0], 2: D.g2[0], 3: D.g3[0] } as Record<1 | 2 | 3, number>,
  sec: { 1: D.g1[1], 2: D.g2[1], 3: D.g3[1] } as Record<1 | 2 | 3, number>,
  re: D.re[0],
  secRe: D.re[1],
  intermediaria: D.intermediaria,
}

/** Relação que os dentes dão (a das malhas): confere com a de parts.json em até 0,005. */
export function relacaoPorDentes(m: Marcha): number | null {
  if (m === 'N') return null
  if (m === '4') return 1
  const k = DENTES.secEntrada / DENTES.piloto
  if (m === 'R') return (k * DENTES.re) / DENTES.secRe
  const g = Number(m) as 1 | 2 | 3
  return (k * DENTES.saida[g]) / DENTES.sec[g]
}

/** Sentido relativo ao da entrada: a ré inverte. */
const sentido = (m: Marcha) => (m === 'R' ? -1 : 1)

/** Rotação do eixo de saída (mesma unidade da entrada, com sinal) pela relação de parts.json. */
export function rotacaoSaida(entrada: number, m: Marcha): number {
  const r = relacaoMarcha(m)
  return r === null ? 0 : (sentido(m) * entrada) / r
}

// ---------------------------------------------------------------- pedal e embreagem

const PEDAL = EMB.pedal
const dist = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])
const BRACO_PEDAL = dist(PEDAL.pivo, PEDAL.presilha) // 55
export const FOLGA_LIVRE = EMB.folga_livre
export const FLEXAO_MAX = EMB.desloc_ponta
/** Quanto o aro do diafragma recua por mm que as pontas dos dedos avançam. */
export const GANHO_ARO = (EMB.r_aro - EMB.r_fulcro) / (EMB.r_fulcro - EMB.r_ponta)

/** Pedal 0 (solto) a 1 (a fundo). */
export const anguloPedal = (p: number) => limitar(p, 0, 1) * EMB.pedal.angulo_max_graus * RAD
/** Curso do cabo na presilha do pedal (mm). */
export const cursoCabo = (p: number) => BRACO_PEDAL * Math.sin(anguloPedal(p))
export const anguloGarfo = (p: number) => Math.asin(cursoCabo(p) / EMB.garfo.braco_cabo)
/** Curso do rolamento de encosto (mm) empurrado pelo garfo. */
export const cursoRolamento = (p: number) => EMB.garfo.braco_rolamento * Math.sin(anguloGarfo(p))
/** Quanto as pontas dos dedos do diafragma já avançaram (mm), depois da folga livre. */
export const flexao = (p: number) => limitar(cursoRolamento(p) - FOLGA_LIVRE, 0, FLEXAO_MAX)
export const recuoPrato = (p: number) => flexao(p) * GANHO_ARO
/** O disco de fricção fica no meio: sobra folga dos dois lados. */
export const recuoDisco = (p: number) => recuoPrato(p) / 2
export const escalaDiafragma = (p: number) => 1 - flexao(p) / FLEXAO_MAX

/** Quanto do giro do motor passa ao eixo piloto: 1 com o pedal solto, 0 com o disco livre (meia flexão). */
export const acoplamento = (p: number) => limitar(1 - flexao(p) / (FLEXAO_MAX / 2), 0, 1)
/** O disco já está livre: só então as luvas podem andar sem raspar. */
export const embreagemAcionada = (p: number) => acoplamento(p) < 0.02

// ---------------------------------------------------------------- alavanca de câmbio (padrão em H)

export type PosicaoH = { col: number; lin: number }
/** Colunas: 0 = 1ª/2ª, 1 = 3ª/4ª, 2 = ré. lin: +1 para a frente (1ª, 3ª, ré), -1 para trás (2ª, 4ª). */
export const POSICOES_H: Record<Marcha, PosicaoH> = {
  '1': { col: 0, lin: 1 },
  '2': { col: 0, lin: -1 },
  '3': { col: 1, lin: 1 },
  '4': { col: 1, lin: -1 },
  R: { col: 2, lin: 1 },
  N: { col: 1, lin: 0 },
}
const ENGATE = 0.98 // |lin| a partir do qual a marcha está engatada

/** Marcha engatada pela posição da alavanca (ponto morto fora do fundo do curso). */
export function marchaDaPosicao({ col, lin }: PosicaoH): Marcha {
  const c = Math.round(col)
  if (Math.abs(col - c) > 0.02) return 'N'
  if (lin >= ENGATE) return (['1', '3', 'R'] as Marcha[])[c] ?? 'N'
  if (lin <= -ENGATE) return (['2', '4'] as Marcha[])[c] ?? 'N'
  return 'N'
}

/** O padrão em H: só se troca de coluna no ponto morto; a ré não tem posição de baixo. */
export function limitarH(atual: PosicaoH, alvo: PosicaoH): PosicaoH {
  const col = limitar(alvo.col, 0, 2)
  if (Math.abs(col - atual.col) > 1e-6) {
    // trocar de coluna só no ponto morto, e então a alavanca anda de lado com o curso de ponto morto
    return Math.abs(atual.lin) < 0.05 ? { col, lin: 0 } : { col: atual.col, lin: limitar(alvo.lin, -1, 1) }
  }
  const noCentro = Math.abs(col - Math.round(col)) > 0.02 // entre duas colunas
  // a ré não tem posição de trás
  const min = Math.round(col) === 2 ? 0 : -1
  return { col, lin: noCentro ? 0 : limitar(alvo.lin, min, 1) }
}

/** Pode sair do ponto morto? Só com a embreagem acionada; senão a luva raspa. */
export function tentarEngatar(destino: Marcha, pedal: number): { ok: boolean; aviso?: string } {
  if (destino === 'N' || embreagemAcionada(pedal)) return { ok: true }
  return { ok: false, aviso: 'Pise a embreagem antes de engatar a marcha (a luva raspa nos dentes).' }
}

/** Deslocamento (mm) das três hastes (e das luvas e da engrenagem da ré) pela posição da alavanca. */
export function deslocamentoHastes({ col, lin }: PosicaoH): { h12: number; h34: number; hre: number } {
  const c = Math.round(col)
  const perto = Math.abs(col - c) < 0.02
  // a alavanca para a frente empurra a haste para trás
  const luva = perto && c <= 1 ? -lin * CAM.curso_luva || 0 : 0
  return {
    h12: c === 0 ? luva : 0,
    h34: c === 1 ? luva : 0,
    hre: perto && c === 2 ? -Math.max(lin, 0) * CAM.curso_re || 0 : 0,
  }
}

// ---------------------------------------------------------------- engrenagens do câmbio

export type AngulosCambio = { sec: number; g1: number; g2: number; g3: number; inter: number; re: number }

/** Ângulo absoluto de cada corpo do câmbio para o ângulo `entrada` do eixo piloto (todos engrenados). */
export function angulosCambio(entrada: number): AngulosCambio {
  const sec = (-entrada * DENTES.piloto) / DENTES.secEntrada
  const g = (n: 1 | 2 | 3) => (-sec * DENTES.sec[n]) / DENTES.saida[n]
  const inter = (-sec * DENTES.secRe) / DENTES.intermediaria
  return { sec, g1: g(1), g2: g(2), g3: g(3), inter, re: (-inter * DENTES.intermediaria) / DENTES.re }
}

/** Novo ângulo do eixo de saída: as marchas à frente andam com a engrenagem engatada; a ré, absoluta. */
export function passoSaida(saida: number, m: Marcha, antes: AngulosCambio, depois: AngulosCambio, dEntrada: number): number {
  switch (m) {
    case '1':
      return saida + depois.g1 - antes.g1
    case '2':
      return saida + depois.g2 - antes.g2
    case '3':
      return saida + depois.g3 - antes.g3
    case '4':
      return saida + dEntrada
    case 'R':
      return depois.re
    default:
      return saida
  }
}

// ---------------------------------------------------------------- diferencial

const BITOLA_TRAS = rawVeiculo.bitola_tras_mm
const ENTRE_EIXOS = rawVeiculo.entre_eixos_mm
export const DENTES_DIF = { coroa: DIF.dentes.coroa, pinhao: DIF.dentes.pinhao, sat: DIF.dentes.satelite, plan: DIF.dentes.planetaria }

/** Raio da curva (mm, no eixo traseiro) e lado (+1 esquerda); Infinity em reta. Ackermann das rodas do lote 12. */
export function curvaDoVolante(volante: number): { raio: number; lado: number } {
  const { e, d } = angulosRodas(setorDoVolante(volante))
  if (!e && !d) return { raio: Infinity, lado: 1 }
  const cot = (g: number) => 1 / Math.tan(Math.abs(g) * RAD)
  return { raio: (ENTRE_EIXOS * (cot(e) + cot(d))) / 2, lado: e > 0 ? 1 : -1 }
}

/**
 * Rotação das duas semiárvores para a rotação de entrada (cardã) e o volante: a média é a entrada
 * dividida pela relação do diferencial; em curva a roda de dentro gira menos.
 */
export function rotacaoSemiarvores(entrada: number, volante: number): { e: number; d: number; media: number } {
  const media = entrada / RELACAO_DIF
  const { raio, lado } = curvaDoVolante(volante)
  const f = Number.isFinite(raio) ? BITOLA_TRAS / 2 / raio : 0
  // curva à esquerda (lado = +1): a roda E é a de dentro
  return { e: media * (1 - lado * f), d: media * (1 + lado * f), media }
}

/** Giro de cada satélite em torno do próprio eixo, relativo à caixa (mesma unidade das rotações). */
export const giroSatelites = (e: number, d: number) => ((DENTES_DIF.plan / DENTES_DIF.sat) * (e - d)) / 2

// ---------------------------------------------------------------- estado, poses e vista explodida

export type Fase = { crank: number; entrada: number; saida: number; cardan: number; coroa: number; esq: number; dir: number }
export const FASE_ZERO: Fase = { crank: 0, entrada: 0, saida: 0, cardan: 0, coroa: 0, esq: 0, dir: 0 }

export type Conjunto = 'embreagem' | 'cambio' | 'diferencial' | 'carroceria' | ConjuntoFreio | ConjuntoAux

const mover = (x: number, y: number, z: number) => new Matrix4().makeTranslation(x * MM, y * MM, z * MM)
const girar = (eixo: Vector3, a: number) => new Matrix4().makeRotationAxis(eixo, a)
/** Giro `a` em torno da reta que passa por `p` (mm) na direção `eixo`. */
function giroEm(p: [number, number, number], eixo: Vector3, a: number) {
  return mover(...p).multiply(girar(eixo, a)).multiply(mover(-p[0], -p[1], -p[2]))
}
const X = new Vector3(1, 0, 0)
const Y = new Vector3(0, 1, 0)
const Z = new Vector3(0, 0, 1)
const eixoPinhao = new Vector3(Math.cos(DIF.inclinacao_pinhao_graus * RAD), Math.sin(DIF.inclinacao_pinhao_graus * RAD), 0)

const [SEC_Y, SEC_Z] = CAM.secundario
const ENTRE_EIXOS_CAMBIO = Math.hypot(SEC_Y, SEC_Z)
/** (y, z) da intermediária da ré, no triângulo dos três eixos (a mesma conta do CAD). */
function posIntermediaria(): [number, number] {
  const ri = (CAM.modulo_re * DENTES.intermediaria) / 2
  const d1 = (CAM.modulo_re * DENTES.re) / 2 + ri
  const d2 = (CAM.modulo_re * DENTES.secRe) / 2 + ri
  const t = (d1 ** 2 - d2 ** 2 + ENTRE_EIXOS_CAMBIO ** 2) / (2 * ENTRE_EIXOS_CAMBIO)
  const h = Math.sqrt(d1 ** 2 - t ** 2)
  const ux = SEC_Y / ENTRE_EIXOS_CAMBIO
  const uz = SEC_Z / ENTRE_EIXOS_CAMBIO
  return [t * ux - h * uz, t * uz + h * ux]
}
const [INT_Y, INT_Z] = posIntermediaria()

type Desloc = Record<string, [number, number, number]>

const GRUPO_CAMBIO: Desloc = {
  cambio: [0, 0, 0],
  tampa_cambio: [0, 0, -230],
  eixo_piloto: [110, 0, 0],
  sincronizador_34: [72, 0, 0],
  haste_34: [72, 0, 0],
  engrenagem_3a: [45, 0, 0],
  engrenagem_2a: [22, 0, 0],
  sincronizador_12: [-6, 0, 0],
  haste_12: [-6, 0, 0],
  engrenagem_1a: [-32, 0, 0],
  engrenagem_re: [-58, 0, 0],
  haste_re: [-58, 0, 0],
  trem_secundario: [0, -85, 0],
  engrenagem_intermediaria_re: [-70, -85, 0],
  eixo_principal: [-40, 0, 0],
  setor_12: [-6, 0, -150],
  setor_34: [22, 0, -150],
}
const ATRAS_DO_CAMBIO = -430
const move = (g: Desloc, dx: number): Desloc => Object.fromEntries(Object.entries(g).map(([k, v]) => [k, [v[0] + dx, v[1], v[2]]]))

export const CONJUNTOS: Record<Conjunto, { nome: string; deslocamento: Desloc; casca: string[]; eixo: string }> = {
  // os três conjuntos dos freios vêm de data/freios.json
  ...CONJUNTOS_FREIO,
  // e os quatro dos auxiliares do motor, de data/auxiliares.json
  ...CONJUNTOS_AUX,
  embreagem: {
    nome: 'Embreagem',
    eixo: 'o eixo do motor, para trás',
    casca: [],
    deslocamento: {
      volante_motor: [0, 0, 0],
      disco_embreagem: [-70, 0, 0],
      disco_pressao: [-130, 0, 0],
      diafragma_embreagem: [-190, 0, 0],
      embreagem: [-250, 0, 0],
      rolamento_encosto: [-330, 0, 0],
      garfo_embreagem: [-330, 0, 0],
      // o câmbio inteiro sai para trás, levando o eixo piloto do cubo do disco
      ...move(GRUPO_CAMBIO, ATRAS_DO_CAMBIO),
    },
  },
  // a carroceria em painéis: cada painel sai pelo caminho de data/paineis.json (lado E; o D é o espelho)
  carroceria: {
    nome: 'Carroceria',
    eixo: 'o caminho de cada painel, em quatro etapas (portas, capô e tampa; para-lamas; laterais e teto; assoalho); os soldados só se afastam',
    casca: [],
    deslocamento: espelharDeslocamento(Object.fromEntries(pecas.filter((p) => p.explode && !p.id.endsWith('_d')).map((p) => [p.id, p.explode!]))),
  },
  cambio: { nome: 'Câmbio de 4 marchas', eixo: 'o eixo principal', casca: ['cambio', 'tampa_cambio'], deslocamento: GRUPO_CAMBIO },
  diferencial: {
    nome: 'Diferencial',
    eixo: 'os semieixos (planetárias, rolamentos) e o pinhão',
    casca: ['carcaca_eixo', 'tampa_diferencial'],
    deslocamento: {
      carcaca_eixo: [0, 0, 0],
      tampa_diferencial: [-320, 0, 0],
      diferencial: [-150, 0, 0],
      eixo_satelites: [-150, 0, 0],
      satelite_dif_a: [-150, 95, 0],
      satelite_dif_b: [-150, -95, 0],
      planetaria_e: [-150, 0, -75],
      planetaria_d: [-150, 0, 75],
      rolamento_dif_e: [-150, 0, -140],
      rolamento_dif_d: [-150, 0, 140],
      semi_arvore_e: [0, 0, 0],
      semi_arvore_d: [0, 0, 0],
      pinhao_diferencial: [95, 5.5, 0],
      rolamento_pinhao: [45, 2.6, 0],
    },
  },
}

// ---------------------------------------------------------------- carroceria por etapas (lote 18)

/** As etapas do Desmontar da carroceria, na ordem em que saem (a volta é a inversa). */
export const ETAPAS_CARROCERIA = ['Portas, capô e tampa', 'Para-lamas e frente', 'Laterais e teto', 'Assoalho e estrutura interna']
/** Etapa (1..4) de cada painel; a "_d" tem a da "_e". */
export const ETAPA_DO_PAINEL: Record<string, number> = Object.fromEntries(pecas.filter((p) => p.etapa).map((p) => [p.id, p.etapa!]))

/**
 * Quanto a etapa `etapa` (1..n) já andou quando a vista explodida toda está em `t` (0..1): as etapas saem uma depois da
 * outra, cada uma com a sua fatia de t. Sem etapa (outros conjuntos), anda junto com t.
 */
export function progressoDaEtapa(etapa: number | undefined, t: number, n = ETAPAS_CARROCERIA.length): number {
  if (!etapa) return t
  return limitar(t * n - (etapa - 1), 0, 1)
}

/** A etapa em curso (1..n) para o progresso t, ou 0 com tudo montado. */
export const etapaEmCurso = (t: number, n = ETAPAS_CARROCERIA.length): number => (t <= 0 ? 0 : Math.min(n, Math.ceil(t * n - 1e-9)))

/** Conjunto a que uma peça pertence (a que abre pelo botão Desmontar / Funcionamento). */
export const CONJUNTO_DA_PECA: Record<string, Conjunto> = (() => {
  const m: Record<string, Conjunto> = {}
  for (const id of ['pedal_embreagem', 'cabo_embreagem', 'garfo_embreagem', 'embreagem', 'disco_pressao', 'disco_embreagem',
    'diafragma_embreagem', 'rolamento_encosto', 'volante_motor']) m[id] = 'embreagem'
  for (const id of [...Object.keys(GRUPO_CAMBIO), 'alavanca_cambio']) m[id] = 'cambio'
  for (const id of [...Object.keys(CONJUNTOS.diferencial.deslocamento), 'cardan']) m[id] = 'diferencial'
  for (const [c, { deslocamento }] of Object.entries(CONJUNTOS_FREIO))
    for (const id of Object.keys(deslocamento)) if (!ehRoda(id)) m[id] = c as Conjunto
  for (const c of CONJUNTOS_AUXILIARES) for (const id of idsDoConjunto(c)) m[id] = c
  for (const id of Object.keys(CONJUNTOS.carroceria.deslocamento)) m[id] = 'carroceria'
  for (const id of ['tubo_freio_diant', 'flexivel_diant_e', 'flexivel_diant_d']) m[id] = 'freio_diant'
  for (const id of ['tubo_freio_tras', 'flexivel_tras_e', 'flexivel_tras_d']) m[id] = 'freio_tras'
  return m
})()
/** O volante do motor e a carcaça abrem também o conjunto vizinho: a peça abre o seu, a menos que o painel mande. */
export const botoesDaPeca = (id: string): Conjunto | null => CONJUNTO_DA_PECA[id] ?? null

const pivoGarfo = (): [number, number, number] => [EMB.garfo.x, EIXO_Y, EMB.garfo.pivo_z]
const presilha = new Vector3(...(PEDAL.presilha as [number, number, number])).multiplyScalar(MM)
const furoGarfo = new Vector3(EMB.garfo.x, EIXO_Y, EMB.garfo.pivo_z - EMB.garfo.braco_cabo).multiplyScalar(MM)

export type EstadoPoses = {
  pedal: number
  alavanca: PosicaoH
  fase: Fase
  /** vista explodida: 0 montado, 1 aberto */
  desmontagem: number
  conjunto: Conjunto | null
}

/**
 * Pose (no referencial do carro, em metros) de cada peça da transmissão que se mexe, com a vista
 * explodida do conjunto aberto. Peças fora do mapa ficam onde estão.
 */
export function posesTransmissao(e: EstadoPoses): Map<string, Matrix4> {
  const m = new Map<string, Matrix4>()
  const { pedal, fase, alavanca } = e
  const y = EIXO_Y
  const ang = angulosCambio(fase.entrada)
  const { h12, h34, hre } = deslocamentoHastes(alavanca)

  // --- embreagem: o giro do virabrequim leva a tampa, o prato e o diafragma; o disco anda com o eixo piloto
  const eixoMotor = (a: number) => giroEm([0, y, 0], X, a)
  const k = escalaDiafragma(pedal)
  const xPivo = EMB.x_fulcro_frente - EMB.espessura_diafragma / 2
  const escala = mover(xPivo * (1 - k), 0, 0).multiply(new Matrix4().makeScale(k, 1, 1))
  m.set('embreagem', eixoMotor(fase.crank))
  m.set('disco_pressao', mover(-recuoPrato(pedal), 0, 0).multiply(eixoMotor(fase.crank)))
  m.set('diafragma_embreagem', eixoMotor(fase.crank).multiply(escala))
  m.set('disco_embreagem', mover(-recuoDisco(pedal), 0, 0).multiply(eixoMotor(fase.entrada)))
  m.set('rolamento_encosto', mover(cursoRolamento(pedal), 0, 0))
  const poseGarfo = giroEm(pivoGarfo(), Y, anguloGarfo(pedal))
  m.set('garfo_embreagem', poseGarfo)
  const pivoPedal = PEDAL.pivo as [number, number, number]
  const posePedal = giroEm(pivoPedal, Z, anguloPedal(pedal))
  m.set('pedal_embreagem', posePedal)

  // --- câmbio
  m.set('eixo_piloto', eixoMotor(fase.entrada))
  m.set('eixo_principal', eixoMotor(fase.saida))
  const sec = (a: number) => giroEm([0, y + SEC_Y, SEC_Z], X, a)
  m.set('trem_secundario', sec(ang.sec))
  m.set('engrenagem_intermediaria_re', giroEm([0, y + INT_Y, INT_Z], X, ang.inter))
  m.set('engrenagem_1a', eixoMotor(ang.g1))
  m.set('engrenagem_2a', eixoMotor(ang.g2))
  m.set('engrenagem_3a', eixoMotor(ang.g3))
  m.set('engrenagem_re', mover(hre, 0, 0).multiply(eixoMotor(fase.saida)))
  m.set('sincronizador_12', mover(h12, 0, 0).multiply(eixoMotor(fase.saida)))
  m.set('sincronizador_34', mover(h34, 0, 0).multiply(eixoMotor(fase.saida)))
  m.set('haste_12', mover(h12, 0, 0))
  m.set('haste_34', mover(h34, 0, 0))
  m.set('haste_re', mover(hre, 0, 0))
  // os setores giram em torno do eixo da alavanca (paralelo a z); a ponta do braço de dentro anda o curso da haste
  const braco = (yi: number) => CAM.trilhos.y - yi
  m.set('setor_12', giroEm([CAM.pos_x + CAM.setores.x12, y + CAM.setores.y12, 0], Z, -Math.asin(limitar(h12 / braco(CAM.setores.y12), -1, 1))))
  m.set('setor_34', giroEm([CAM.pos_x + CAM.setores.x34, y + CAM.setores.y34, 0], Z, -Math.asin(limitar(h34 / braco(CAM.setores.y34), -1, 1))))
  // alavanca: inclina para os lados (colunas) e para a frente e para trás
  const [px, py, pz] = CAM.alavanca.pivo as [number, number, number]
  const lateral = (alavanca.col - 1) * CAM.alavanca.lateral_graus * RAD
  const frente = alavanca.lin * CAM.alavanca.frente_graus * RAD
  m.set('alavanca_cambio', giroEm([px, py, pz], Z, -frente).multiply(giroEm([px, py, pz], X, lateral)))

  // --- diferencial
  const eixoTras = (z: number) => [DIF.pos[0], DIF.pos[1], z] as [number, number, number]
  const O = DIF.pos as [number, number, number]
  const casa = giroEm(O, Z, fase.coroa)
  m.set('diferencial', casa)
  m.set('eixo_satelites', casa.clone())
  const spin = giroSatelites(fase.esq, fase.dir)
  m.set('satelite_dif_a', casa.clone().multiply(giroEm(O, Y, spin)))
  m.set('satelite_dif_b', casa.clone().multiply(giroEm(O, Y, -spin)))
  m.set('planetaria_e', giroEm(O, Z, fase.esq))
  m.set('planetaria_d', giroEm(O, Z, fase.dir))
  m.set('semi_arvore_e', giroEm(eixoTras(0), Z, fase.esq))
  m.set('semi_arvore_d', giroEm(eixoTras(0), Z, fase.dir))
  m.set('pinhao_diferencial', giroEm(O, eixoPinhao, fase.cardan))
  m.set('cardan', giroEm([-502.5, 364.2, 0], eixoPinhao, fase.cardan))

  // --- vista explodida do conjunto aberto
  if (e.conjunto && e.desmontagem > 0) {
    for (const [id, d] of Object.entries(CONJUNTOS[e.conjunto].deslocamento)) {
      const f = e.conjunto === 'carroceria' ? progressoDaEtapa(ETAPA_DO_PAINEL[id], e.desmontagem) : e.desmontagem
      const t = mover(d[0] * f, d[1] * f, d[2] * f)
      m.set(id, t.multiply(m.get(id) ?? new Matrix4()))
    }
  }

  // --- o cabo acompanha o pedal e o garfo (inclusive o garfo explodido)
  const a1 = presilha.clone().applyMatrix4(posePedal)
  const b1 = furoGarfo.clone().applyMatrix4(m.get('garfo_embreagem') ?? poseGarfo)
  m.set('cabo_embreagem', ligacao(presilha, furoGarfo, a1, b1))
  return m
}

/** Todos os ids que a pose pode mexer (as outras peças nem entram no laço do quadro). */
export const IDS_MOVEIS = new Set<string>([
  'embreagem', 'disco_pressao', 'diafragma_embreagem', 'disco_embreagem', 'rolamento_encosto', 'garfo_embreagem',
  'pedal_embreagem', 'cabo_embreagem', 'eixo_piloto', 'eixo_principal', 'trem_secundario', 'engrenagem_intermediaria_re',
  'engrenagem_1a', 'engrenagem_2a', 'engrenagem_3a', 'engrenagem_re', 'sincronizador_12', 'sincronizador_34', 'haste_12',
  'haste_34', 'haste_re', 'setor_12', 'setor_34', 'alavanca_cambio', 'diferencial', 'eixo_satelites', 'satelite_dif_a',
  'satelite_dif_b', 'planetaria_e', 'planetaria_d', 'semi_arvore_e', 'semi_arvore_d', 'pinhao_diferencial', 'cardan',
  ...Object.keys(CONJUNTOS.embreagem.deslocamento), ...Object.keys(CONJUNTOS.cambio.deslocamento),
  ...Object.keys(CONJUNTOS.diferencial.deslocamento),
])

/** Item que a peça representa na figura dela (o primeiro de itens_ref, de preferência o da própria figura). */
export function itemDaPeca(p: Pick<Peca, 'ref_fig' | 'itens_ref'>): number | undefined {
  const refs = (p.itens_ref ?? []).map((r) => itemDoCatalogo(r, figuras)).filter((i): i is NonNullable<typeof i> => !!i)
  return (refs.find((i) => i.fig === p.ref_fig) ?? refs[0])?.item
}
