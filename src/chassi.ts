/**
 * Cinemática da direção e das suspensões: funções puras do ângulo do volante e do curso de cada roda.
 * Tudo no referencial do carro, em mm (x frente, y cima, z direita). Cada pose é a matriz que leva a
 * peça da posição do modelo à posição atual.
 *
 * Direção: o paralelogramo (Pitman, barra central, intermediário) é exato. Com as juntas do
 * parts.json, ligar os tirantes rigidamente a um ponto fixo da barra daria anti-Ackermann e travaria;
 * por isso os ângulos das rodas seguem Ackermann (entre-eixos e pinos mestres) e a rótula de dentro
 * de cada tirante desliza alguns centímetros ao longo da barra central. O comprimento dos tirantes é
 * constante e a junta externa coincide sempre com o braço curvo.
 */
import freios from '../data/freios.json'
import { Euler, Matrix4, Quaternion, Vector3 } from 'three'
import { pecas, rawVeiculo, type Peca } from './data'

export const VOLANTE_MAX = 540 // graus para cada lado (cerca de 3 voltas de batente a batente)
export const RODA_DENTRO_MAX = 33 // graus; acima disso o braço de direção e a pinça tocam peças no alto do curso
/** Giro do setor (braço Pitman) no batente; escolhido para o menor deslizamento das rótulas. */
export const SETOR_MAX = 39 // graus
/**
 * Curso (mm) das rodas de cada eixo, até onde a varredura do verificar_interferencias.py passa sem
 * toque. Na frente, abaixo de -40 o braço de direção encontra a bandeja inferior e acima de +70, a
 * caixa de direção; atrás, com o eixo inclinado, abaixo de -50 a barra lateral encontra o braço
 * superior e acima de +60 o pneu encontra o paralama interno.
 */
export const CURSO_DIANT: [number, number] = [-40, 70]
export const CURSO_TRAS: [number, number] = [-50, 60]

export type Canto = 'de' | 'dd' | 'te' | 'td'
export type Cursos = Record<Canto, number>
export const CANTOS: Canto[] = ['de', 'dd', 'te', 'td']
export const SEM_CURSO: Cursos = { de: 0, dd: 0, te: 0, td: 0 }

export const limitar = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v))
export const limitesDe = (c: Canto) => (c[0] === 'd' ? CURSO_DIANT : CURSO_TRAS)
export const limitarCurso = (c: Canto, v: number) => limitar(v, ...limitesDe(c))

const RAD = Math.PI / 180
const peca = (id: string): Peca => pecas.find((p) => p.id === id)!
const posDe = (id: string) => new Vector3(...peca(id).geo.pos)
const V = (x: number, y: number, z: number) => new Vector3(x, y, z)

/** Pontas (-h/2, +h/2) do eixo de um cilindro. */
export function extremos(id: string): [Vector3, Vector3] {
  const { pos, rot = [0, 0, 0], h } = peca(id).geo
  const meio = V(0, h! / 2, 0).applyEuler(new Euler(rot[0] * RAD, rot[1] * RAD, rot[2] * RAD))
  return [V(...pos).sub(meio), V(...pos).add(meio)]
}

// ---------------------------------------------------------------- matrizes

const mover = (t: Vector3) => new Matrix4().makeTranslation(t.x, t.y, t.z)
/** Rotação `m` em torno do ponto `c`. */
const emTorno = (c: Vector3, m: Matrix4) => mover(c).multiply(m).multiply(mover(c.clone().negate()))
const giro = (c: Vector3, eixo: Vector3, angulo: number) =>
  emTorno(c, new Matrix4().makeRotationAxis(eixo.clone().normalize(), angulo))

/**
 * Peça esticada entre duas juntas: leva (a0, b0) a (a1, b1), girando e, se o comprimento mudar,
 * escalando só ao longo do eixo (mola que comprime, amortecedor que encurta).
 */
export function ligacao(a0: Vector3, b0: Vector3, a1: Vector3, b1: Vector3): Matrix4 {
  const d0 = b0.clone().sub(a0)
  const d1 = b1.clone().sub(a1)
  const n = d0.clone().normalize()
  const k = d1.length() / d0.length() - 1
  const escala = new Matrix4().set(
    1 + k * n.x * n.x, k * n.x * n.y, k * n.x * n.z, 0,
    k * n.y * n.x, 1 + k * n.y * n.y, k * n.y * n.z, 0,
    k * n.z * n.x, k * n.z * n.y, 1 + k * n.z * n.z, 0,
    0, 0, 0, 1,
  )
  const q = new Quaternion().setFromUnitVectors(n, d1.clone().normalize())
  return mover(a1).multiply(new Matrix4().makeRotationFromQuaternion(q)).multiply(escala).multiply(mover(a0.clone().negate()))
}

const aplicar = (m: Matrix4, p: Vector3) => p.clone().applyMatrix4(m)

// ---------------------------------------------------------------- direção

const pitman = peca('braco_pitman').geo
/** Olhais do Pitman e do intermediário (pecas: pivos_braco no gerar_pecas.py). */
export const PIVO_BRACO_X = pitman.pos[0] - pitman.dim![0] / 2 + 24
export const BRACO_SETOR = pitman.pos[0] + pitman.dim![0] / 2 - 20 - PIVO_BRACO_X

const pivoInf = posDe('pivo_inf_e')
const pivoSup = posDe('pivo_sup_e')
const eixoRodaY = posDe('roda_diant_e').y
/** Distância entre os pinos mestres na altura do eixo da roda. */
export const TRILHA_PINOS =
  2 * Math.abs(pivoInf.z + ((pivoSup.z - pivoInf.z) * (eixoRodaY - pivoInf.y)) / (pivoSup.y - pivoInf.y))
const ENTRE_EIXOS = rawVeiculo.entre_eixos_mm

/** Giro do setor (graus; positivo = esquerda) para o volante (graus; positivo = horário, direita). */
export const setorDoVolante = (volante: number) => (-limitar(volante, -VOLANTE_MAX, VOLANTE_MAX) / VOLANTE_MAX) * SETOR_MAX

/** Ângulo das rodas dianteiras (graus; positivo = esquerda): Ackermann, com a de dentro em até RODA_DENTRO_MAX. */
export function angulosRodas(setor: number): { e: number; d: number } {
  if (!setor) return { e: 0, d: 0 }
  const dentro = (Math.min(Math.abs(setor), SETOR_MAX) / SETOR_MAX) * RODA_DENTRO_MAX
  const fora = Math.atan(1 / (1 / Math.tan(dentro * RAD) + TRILHA_PINOS / ENTRE_EIXOS)) / RAD
  return setor > 0 ? { e: dentro, d: fora } : { e: -fora, d: -dentro }
}

/** Deslocamento da barra central: ela anda sem girar, na ponta dos dois braços. */
export const deslocamentoBarra = (setor: number) =>
  V(BRACO_SETOR * (Math.cos(setor * RAD) - 1), 0, -BRACO_SETOR * Math.sin(setor * RAD))

// ---------------------------------------------------------------- suspensão dianteira

/** Eixos das bandejas (longitudinais) no lado esquerdo, (y, z): pecas_cad/bandeja_*_e.py. */
export const EIXO_BANDEJA_INF: [number, number] = [250, -260]
export const EIXO_BANDEJA_SUP: [number, number] = [540, -420]

type Lado = 'e' | 'd'
const sinal = (l: Lado) => (l === 'e' ? -1 : 1)
const lado = (v: Vector3, s: number) => V(v.x, v.y, s < 0 ? v.z : -v.z)

export function suspensaoDianteira(l: Lado, curso: number) {
  const s = sinal(l)
  const c = limitar(curso, ...CURSO_DIANT)
  const A = V(pivoInf.x, EIXO_BANDEJA_INF[0], -s * EIXO_BANDEJA_INF[1])
  const B = V(pivoInf.x, EIXO_BANDEJA_SUP[0], -s * EIXO_BANDEJA_SUP[1])
  const L0 = lado(pivoInf, s)
  const U0 = lado(pivoSup, s)
  // bandeja de baixo: o pivô sobe `c`
  const anguloInf = Math.asin((-s * c) / Math.abs(L0.z - A.z))
  const mInf = giro(A, V(1, 0, 0), anguloInf)
  const L = aplicar(mInf, L0)
  // pivô de cima: no arco da bandeja de cima e à distância da ponta de eixo do de baixo
  const r = Math.hypot(U0.y - B.y, U0.z - B.z)
  const D = Math.hypot(U0.y - L0.y, U0.z - L0.z)
  const dy = L.y - B.y
  const dz = L.z - B.z
  const d = Math.hypot(dy, dz)
  const a = (r * r - D * D + d * d) / (2 * d)
  const h = Math.sqrt(r * r - a * a)
  const U = [1, -1]
    .map((k) => V(U0.x, B.y + (a * dy - k * h * dz) / d, B.z + (a * dz + k * h * dy) / d))
    .sort((p, q) => p.distanceTo(U0) - q.distanceTo(U0))[0]
  const polar = (p: Vector3, o: Vector3) => Math.atan2(p.z - o.z, p.y - o.y)
  const dif = (x: number) => Math.atan2(Math.sin(x), Math.cos(x))
  const anguloSup = dif(polar(U, B) - polar(U0, B))
  const anguloPonta = dif(polar(U, L) - polar(U0, L0))
  const mSup = giro(B, V(1, 0, 0), anguloSup)
  const mPonta = mover(L).multiply(new Matrix4().makeRotationX(anguloPonta)).multiply(mover(L0.clone().negate()))
  return { anguloInf, anguloSup, mInf, mSup, mPonta, pivoInf: L, pivoSup: U }
}

/** Mola ou amortecedor dianteiro: topo fixo no chassi, base na bandeja de baixo. */
export function colunaDianteira(id: 'mola_diant' | 'amort_diant', l: Lado, curso: number) {
  const { pos, h } = peca(`${id}_${l}`).geo
  const topo = V(pos[0], pos[1] + h! / 2, pos[2])
  const base0 = V(pos[0], pos[1] - h! / 2, pos[2])
  const base = aplicar(suspensaoDianteira(l, curso).mInf, base0)
  return { matriz: ligacao(topo, base0, topo, base), comprimento: topo.distanceTo(base), livre: h! }
}

/** Ponta de eixo (com disco, pinça, roda, pivôs e braço curvo): suspensão e, depois, giro no pino. */
export function pontaDeEixo(l: Lado, curso: number, esterco: number) {
  const s = suspensaoDianteira(l, curso)
  return giro(s.pivoInf, s.pivoSup.clone().sub(s.pivoInf), esterco * RAD).multiply(s.mPonta)
}

export function tirante(l: Lado, curso: number, setor: number) {
  const s = sinal(l)
  const [fora0, dentro0] = extremos(`tirante_ext_${l}`)
  const comprimento = fora0.distanceTo(dentro0)
  const fora = aplicar(pontaDeEixo(l, curso, angulosRodas(setor)[l]), fora0)
  const barra = deslocamentoBarra(setor)
  const x = dentro0.x + barra.x
  const resto = comprimento ** 2 - (fora.x - x) ** 2 - (fora.y - dentro0.y) ** 2
  const dentro = V(x, dentro0.y, fora.z - s * Math.sqrt(Math.max(0, resto)))
  return {
    fora,
    dentro,
    comprimento,
    /** quanto a rótula de dentro andou ao longo da barra central (mm) */
    desliza: dentro.z - (dentro0.z + barra.z),
    matriz: ligacao(fora0, dentro0, fora, dentro),
  }
}

// ---------------------------------------------------------------- suspensão traseira

const CENTRO_EIXO = posDe('carcaca_eixo')
const BITOLA_TRAS = 2 * Math.abs(posDe('roda_tras_e').z)

function olhais(id: string, meio: number): [Vector3, Vector3] {
  const { pos, rot = [0, 0, 0] } = peca(id).geo
  const d = V(meio, 0, 0).applyEuler(new Euler(rot[0] * RAD, rot[1] * RAD, rot[2] * RAD))
  return [V(...pos).add(d), V(...pos).sub(d)] // [frente, trás]
}

/** Elos do eixo rígido: [junta no chassi, junta no eixo]. Meias distâncias entre olhais de pecas_cad. */
export const ELOS: Record<string, [Vector3, Vector3]> = {
  braco_ctrl_inf_e: olhais('braco_ctrl_inf_e', 255),
  braco_ctrl_inf_d: olhais('braco_ctrl_inf_d', 255),
  braco_ctrl_sup_e: olhais('braco_ctrl_sup_e', 168),
  braco_ctrl_sup_d: olhais('braco_ctrl_sup_d', 168),
  // barra lateral: presa ao chassi à direita e ao eixo à esquerda
  barra_lateral: [posDe('barra_lateral').add(V(0, 0, 545)), posDe('barra_lateral').add(V(0, 0, -545))],
}

/** Sistema pequeno (4×4) por eliminação de Gauss. */
function resolver(A: number[][], b: number[]) {
  const n = b.length
  for (let i = 0; i < n; i++)
    for (let k = i + 1; k < n; k++) {
      const f = A[k][i] / A[i][i]
      for (let j = i; j < n; j++) A[k][j] -= f * A[i][j]
      b[k] -= f * b[i]
    }
  const x = new Array<number>(n).fill(0)
  for (let i = n - 1; i >= 0; i--) x[i] = (b[i] - A[i].slice(i + 1).reduce((s, v, j) => s + v * x[i + 1 + j], 0)) / A[i][i]
  return x
}

/**
 * Pose do eixo traseiro: a altura e a inclinação vêm dos cursos; o avanço, o deslocamento lateral e
 * os giros pequenos (arfagem e guinada) são os que menos mudam o comprimento dos cinco elos.
 */
export function eixoTraseiro(e: number, d: number) {
  const ce = limitar(e, ...CURSO_TRAS)
  const cd = limitar(d, ...CURSO_TRAS)
  const altura = (ce + cd) / 2
  const rolagem = Math.asin((ce - cd) / BITOLA_TRAS)
  const montar = ([tx, tz, arfagem, guinada]: number[]) =>
    mover(CENTRO_EIXO.clone().add(V(tx, altura, tz)))
      .multiply(new Matrix4().makeRotationFromEuler(new Euler(rolagem, guinada, arfagem, 'ZYX')))
      .multiply(mover(CENTRO_EIXO.clone().negate()))
  const erros = (u: number[]) => {
    const m = montar(u)
    return Object.values(ELOS).map(([chassi, eixo]) => aplicar(m, eixo).distanceTo(chassi) - eixo.distanceTo(chassi))
  }
  let u = [0, 0, 0, 0]
  const passos = [0.01, 0.01, 1e-5, 1e-5]
  for (let it = 0; it < 8; it++) {
    const r = erros(u)
    const J = passos.map((p, j) => erros(u.map((v, k) => (k === j ? v + p : v))).map((v, i) => (v - r[i]) / p))
    // mínimos quadrados amortecidos
    const A = J.map((a, i) => J.map((b, j) => a.reduce((s, v, k) => s + v * b[k], 0) + (i === j ? 1e-6 : 0)))
    const g = J.map((a) => -a.reduce((s, v, k) => s + v * r[k], 0))
    const du = resolver(A, g)
    u = u.map((v, i) => v + du[i])
  }
  return { matriz: montar(u), erros: erros(u) }
}

/** Mola ou amortecedor traseiro: topo no chassi, base no eixo. */
export function colunaTraseira(id: 'mola_tras' | 'amort_tras', l: Lado, eixo: Matrix4) {
  const { pos, h } = peca(`${id}_${l}`).geo
  const topo = V(pos[0], pos[1] + h! / 2, pos[2])
  const base0 = V(pos[0], pos[1] - h! / 2, pos[2])
  const base = aplicar(eixo, base0)
  return { matriz: ligacao(topo, base0, topo, base), comprimento: topo.distanceTo(base), livre: h! }
}

const NO_EIXO = ['carcaca_eixo', 'diferencial', 'tampa_diferencial', 'semi_arvore_e', 'semi_arvore_d', 'tambor_tras_e',
  'tambor_tras_d', 'cilindro_roda_tras_e', 'cilindro_roda_tras_d', 'roda_tras_e', 'roda_tras_d',
  // o interior do diferencial (lote 15a) acompanha a carcaça
  'pinhao_diferencial', 'satelite_dif_a', 'satelite_dif_b', 'planetaria_e', 'planetaria_d', 'eixo_satelites',
  'rolamento_dif_e', 'rolamento_dif_d', 'rolamento_pinhao',
  // as buchas e o isolador de baixo da suspensão traseira (lote 20): as pontas que estão no eixo
  'isolador_inf_mola_e', 'isolador_inf_mola_d', 'bucha_inf_amort_e', 'bucha_inf_amort_d', 'bucha_braco_inf_tras_e',
  'bucha_braco_inf_tras_d', 'bucha_braco_sup_tras_e', 'bucha_braco_sup_tras_d', 'bucha_barra_lateral_eixo',
  // o freio traseiro por dentro (lote 15b)
  ...['espelho_freio', 'sapata_prim', 'sapata_sec', 'pistao_cil_frente', 'pistao_cil_tras', 'coifa_cil_frente', 'coifa_cil_tras',
    'mola_retorno_sup', 'mola_retorno_inf', 'regulador_freio', 'alavanca_estac'].flatMap((id) => [`${id}_e`, `${id}_d`])]
const NA_PONTA = ['ponta_eixo', 'disco_diant', 'pinca', 'roda_diant', 'braco_curvo', 'pivo_inf', 'pivo_sup',
  'suporte_pinca', 'pistao_pinca', 'pastilha_int', 'pastilha_ext', 'pinos_guia', 'sangrador']

/** Flexível do freio: uma ponta fica na carroceria, a outra acompanha a roda (matriz `roda`). */
export function flexivel(onde: 'diant' | 'tras', l: Lado, roda: Matrix4) {
  const f = freios.flexiveis[`flexivel_${onde}_e`]
  const ponto = ([x, y, z]: number[]) => V(x, y, -sinal(l) * z)
  const [a, b] = [ponto(f.chassi), ponto(f.roda)]
  return ligacao(a, b, a, aplicar(roda, b))
}

// ---------------------------------------------------------------- tudo junto

/** Matriz de cada peça que sai do lugar com o volante (graus) e os cursos (mm). */
export function posesChassi(volante: number, cursos: Cursos): Map<string, Matrix4> {
  const poses = new Map<string, Matrix4>()
  const setor = setorDoVolante(volante)
  if (volante) {
    for (const id of ['volante', 'coluna_direcao']) {
      const [a, b] = extremos(id)
      // o eixo aponta para o motorista: horário para ele é giro negativo
      poses.set(id, giro(a, b.clone().sub(a), -limitar(volante, -VOLANTE_MAX, VOLANTE_MAX) * RAD))
    }
    // o botão da buzina gira com o volante
    poses.set('botao_buzina', poses.get('volante')!)
    for (const id of ['braco_pitman', 'braco_intermediario']) {
      const { pos } = peca(id).geo
      poses.set(id, giro(V(PIVO_BRACO_X, pos[1], pos[2]), V(0, 1, 0), setor * RAD))
    }
    poses.set('barra_central', mover(deslocamentoBarra(setor)))
  }
  const rodas = angulosRodas(setor)
  for (const l of ['e', 'd'] as Lado[]) {
    const c = cursos[`d${l}`]
    if (!c && !volante) continue
    const s = suspensaoDianteira(l, c)
    const ponta = pontaDeEixo(l, c, rodas[l])
    for (const id of NA_PONTA) poses.set(`${id}_${l}`, ponta)
    poses.set(`flexivel_diant_${l}`, flexivel('diant', l, ponta))
    poses.set(`tirante_ext_${l}`, tirante(l, c, setor).matriz)
    if (!c) continue
    poses.set(`bandeja_inf_${l}`, s.mInf)
    poses.set(`bandeja_sup_${l}`, s.mSup)
    for (const id of ['mola_diant', 'amort_diant'] as const) poses.set(`${id}_${l}`, colunaDianteira(id, l, c).matriz)
  }
  if (cursos.te || cursos.td) {
    const eixo = eixoTraseiro(cursos.te, cursos.td).matriz
    for (const id of NO_EIXO) poses.set(id, eixo)
    for (const [id, [chassi, ponta]] of Object.entries(ELOS))
      poses.set(id, ligacao(chassi, ponta, chassi, aplicar(eixo, ponta)))
    for (const l of ['e', 'd'] as Lado[]) poses.set(`flexivel_tras_${l}`, flexivel('tras', l, eixo))
    for (const l of ['e', 'd'] as Lado[])
      for (const id of ['mola_tras', 'amort_tras'] as const) poses.set(`${id}_${l}`, colunaTraseira(id, l, eixo).matriz)
    // cardã: junta da frente no câmbio, a de trás no pinhão
    const [a, b] = extremos('cardan')
    const [frente, tras] = a.x > b.x ? [a, b] : [b, a]
    poses.set('cardan', ligacao(frente, tras, frente, aplicar(eixo, tras)))
  }
  return poses
}

// ---------------------------------------------------------------- barra estabilizadora e lombada

/** x (mm) da ponta da barra estabilizadora dianteira, presa à bandeja, e do trecho que não se mexe. */
export const BARRA_PONTA = { x: 1390, y: 200, z: 540 }
export const BARRA_FIXA_X = 1560

/**
 * Torção da barra estabilizadora: quanto sobe um ponto dela (mm). O trecho da frente fica nos
 * mancais; cada ponta acompanha a bandeja do próprio lado.
 */
export function subidaDaBarra(x: number, z: number, cursos: Cursos) {
  const peso = limitar((BARRA_FIXA_X - x) / (BARRA_FIXA_X - BARRA_PONTA.x), 0, 1)
  if (!peso) return 0
  const l: Lado = z < 0 ? 'e' : 'd'
  const ponta = V(BARRA_PONTA.x, BARRA_PONTA.y, sinal(l) * BARRA_PONTA.z)
  return peso * (aplicar(suspensaoDianteira(l, cursos[`d${l}`]).mInf, ponta).y - ponta.y)
}

export const ATRASO_LOMBADA = 0.35 // s entre uma roda e a seguinte
const SUBIDA = 0.4 // s de cada metade
export const DURACAO_LOMBADA = ATRASO_LOMBADA * (CANTOS.length - 1) + 2 * SUBIDA

/** Curso extra (mm) de uma roda t segundos depois de a lombada começar: sobe e volta passando um pouco. */
export function lombada(t: number, canto: Canto) {
  const u = t - CANTOS.indexOf(canto) * ATRASO_LOMBADA
  if (u <= 0 || u >= 2 * SUBIDA) return 0
  return u < SUBIDA ? limitesDe(canto)[1] * Math.sin((Math.PI * u) / SUBIDA) : -30 * Math.sin((Math.PI * (u - SUBIDA)) / SUBIDA)
}

/** Cursos dos controles somados à lombada em andamento, dentro dos limites. */
export function cursosEfetivos(cursos: Cursos, t: number | null): Cursos {
  if (t === null) return cursos
  return Object.fromEntries(CANTOS.map((c) => [c, limitarCurso(c, cursos[c] + lombada(t, c))])) as Cursos
}
