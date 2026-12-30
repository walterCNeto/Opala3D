// Planejador das linhas: refaz só os trechos de linha que atravessam (ou chegam a menos de 3 mm de) uma peça ou outra linha,
// medindo pela malha e pelo raio externo (tools/folga_linhas.ts). O trecho ruim é contornado por uma busca A* numa grade de
// voxels, o traçado é simplificado em cantos e arredondado com o raio mínimo da linha; os chicotes que correm juntos são
// declarados num feixe. Lê e grava data/linhas.json (passo do tools/gerar_tudo.py, depois do gerar_bocais.py); as
// passagens (furos) e os desvios à mão vêm de tools/planejar_linhas_dados.json.
// Uso: node tools/planejar_linhas.mjs [--dry] [id ...]
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'

const raiz = fileURLToPath(new URL('..', import.meta.url))
const DRY = process.argv.includes('--dry')
const vite = await createServer({ root: raiz, server: { middlewareMode: true, hmr: false, watch: null }, appType: 'custom', logLevel: 'error' })
try {
  const F = await vite.ssrLoadModule('/tools/folga_linhas.ts')
  const L = await vite.ssrLoadModule('/src/linhas.ts')
  const { Vector3 } = await vite.ssrLoadModule('three')
  const arquivo = `${raiz}data/linhas.json`
  const bruto = readFileSync(arquivo, 'utf-8')
  const dados = JSON.parse(bruto.replace(/^\uFEFF/, ''))
  const mao = JSON.parse(readFileSync(`${raiz}tools/planejar_linhas_dados.json`, 'utf-8'))

  const linhas = dados.linhas
  for (const l of linhas) {
    delete l.isenta // as isenções por caixa: a folga agora é pela malha
    delete l.pontas_em
    delete l.passagens
    // o traçado de origem do chicote, de onde o lote 21 tira os conectores e os passa-fios
    if (l.sistema === 'chicote') l.pontos_base ??= structuredClone(l.pontos)
    if (mao.passagens[l.id]) l.passagens = mao.passagens[l.id]
  }

  // desvios à mão: os cantos do traçado (a ponta continua na boca); o planejador ainda confere e contorna o que sobrar
  for (const l of linhas) {
    const d = mao.desvios[l.id]
    if (!d) continue
    const cantos = d.cantos.map((p) => new Vector3(...p))
    if (l.origem.bocal) cantos[0] = L.bocalNoMundo(l.origem.peca, l.origem.bocal).pos
    if (l.destino.bocal) cantos[cantos.length - 1] = L.bocalNoMundo(l.destino.peca, l.destino.bocal).pos
    l.modo = 'curva'
    l.pontos = L.arredondarCantos(cantos, l.raio_min_mm * 1.3).map((p) => p.toArray().map((x) => Math.round(x * 100) / 100))
  }

  const malhas = await F.malhasDoCarro()
  const casos = F.casosExtremos()
  const repouso = F.obstaculos(malhas, [])
  const varridos = F.obstaculos(malhas, casos)
  const CARROCERIA = F.CARROCERIA

  const V = (p) => new Vector3(p[0], p[1], p[2])
  // o chicote atravessa a chapa nos passa-fios: furo declarado em cada um que o tronco usa
  const { pecas } = await vite.ssrLoadModule('/src/data.ts')
  const PASSA_FIOS = pecas.filter((p) => p.id.startsWith('passa_fio_'))
  for (const l of linhas) {
    if (l.sistema !== 'chicote') continue
    const am = F.amostrar(l)
    for (const pf of PASSA_FIOS) {
      const c = V(pf.geo.pos)
      if (!am.p.some((p) => p.distanceTo(c) < 45)) continue
      for (const peca of CARROCERIA) {
        const o = repouso.find((x) => x.id === peca)
        if (o && F.distanciaA(o, c.x, c.y, c.z, 30) < 30)
          (l.passagens ??= []).push({ peca, ponto: pf.geo.pos.map(Math.round), raio_mm: 35, motivo: `furo do passa-fio ${pf.id}` })
      }
    }
  }
  const M = F.MARGEM_MM
  const feixes = []

  // rotas já achadas (data/linhas_rotas.json): a mesma entrada leva à mesma rota, que só é conferida de novo
  const arqRotas = `${raiz}data/linhas_rotas.json`
  const rotas = existsSync(arqRotas) && !process.argv.includes('--do-zero') ? JSON.parse(readFileSync(arqRotas, 'utf-8')).rotas : {}
  const chaveDaEntrada = (l) =>
    createHash('sha1').update(JSON.stringify([l.pontos, l.modo, l.presilhas, l.passagens ?? [], l.diametro_mm, l.raio_min_mm])).digest('hex')
  const chaves = new Map()
  for (const l of linhas) {
    const chave = chaveDaEntrada(l)
    chaves.set(l.id, chave)
    const r = rotas[l.id]
    if (r?.entrada !== chave) continue
    l.pontos = structuredClone(r.pontos)
    l.modo = r.modo
    l.presilhas = structuredClone(r.presilhas)
  }

  // ------------------------------------------------------------ linhas já aceitas, numa grade
  const CEL = 24
  const grade = new Map()
  const chaveDe = (x, y, z) => `${x},${y},${z}`
  const aceitas = []
  const aceitar = (a) => {
    aceitas.push(a)
    for (const p of a.p) {
      const c = chaveDe(Math.floor(p.x / CEL), Math.floor(p.y / CEL), Math.floor(p.z / CEL))
      let v = grade.get(c)
      if (!v) grade.set(c, (v = []))
      v.push({ a, p })
    }
  }
  const chicote = (l) => l.sistema === 'chicote'
  /** A menor folga (distância entre eixos menos os raios) do ponto às linhas aceitas; os chicotes se juntam num feixe. */
  function folgaAsLinhas(l, p, raio) {
    let pior = Infinity
    const [x, y, z] = [Math.floor(p.x / CEL), Math.floor(p.y / CEL), Math.floor(p.z / CEL)]
    for (let i = -1; i <= 1; i++)
      for (let j = -1; j <= 1; j++)
        for (let k = -1; k <= 1; k++)
          for (const { a, p: q } of grade.get(chaveDe(x + i, y + j, z + k)) ?? []) {
            if (a.linha.id === l.id || (chicote(l) && chicote(a.linha))) continue
            if (F.juntas(l.id, p, a.linha.id, q, mao.feixes)) continue
            pior = Math.min(pior, p.distanceTo(q) - raio - a.raio)
          }
    return pior
  }

  // ------------------------------------------------------------ o que um ponto da linha pode tocar
  function contexto(l, lista) {
    const raio = l.diametro_mm / 2
    const curva = L.curvaDe(l)
    const presas = l.presilhas.map((c) => ({ peca: c.peca, p: curva.getPointAt(c.s) }))
    const presoEm = (p, id) =>
      presas.some((c) => (c.peca === id || (c.peca === 'monobloco' && CARROCERIA.has(id))) && c.p.distanceTo(p) <= F.JANELA_PRESILHA_MM)
    /** Folga que falta em `p` (0 = livre). `extra`: margem a mais na busca. */
    const falta = (p, extra = 0) => {
      const ate = raio + M + extra
      let pior = 0
      for (const o of lista) {
        const c = o.caixa
        if (p.x < c[0] - ate || p.x > c[3] + ate || p.y < c[1] - ate || p.y > c[4] + ate || p.z < c[2] - ate || p.z > c[5] + ate) continue
        const d = F.distanciaA(o, p.x, p.y, p.z, ate)
        if (d < ate - 1e-6 && !F.isentaNoPonto(l, p, o.id) && !presoEm(p, o.id)) {
          pior = Math.max(pior, ate - d)
          if (pior > 0) return pior
        }
      }
      const f = folgaAsLinhas(l, p, raio)
      return f < M + extra ? M + extra - f : 0
    }
    return { raio, falta, presas }
  }

  const livreSegmento = (ctx, a, b, extra) => {
    const n = Math.max(1, Math.ceil(a.distanceTo(b) / 4))
    const p = new Vector3()
    for (let i = 0; i <= n; i++) if (ctx.falta(p.copy(a).lerp(b, i / n), extra)) return false
    return true
  }

  // ------------------------------------------------------------ A*
  function buscar(ctx, l, a, b, caixa, h, extra) {
    const orig = [Math.min(a.x, b.x), Math.min(a.y, b.y), Math.min(a.z, b.z)]
    const lo = [0, 1, 2].map((e) => Math.floor((caixa[e] - a.getComponent(e)) / h))
    const hi = [0, 1, 2].map((e) => Math.ceil((caixa[e + 3] - a.getComponent(e)) / h))
    const dim = [0, 1, 2].map((e) => hi[e] - lo[e] + 1)
    void orig
    const total = dim[0] * dim[1] * dim[2]
    if (total > 2e7) return null
    const g = new Float32Array(total).fill(Infinity)
    const pai = new Int32Array(total).fill(-1)
    const estado = new Uint8Array(total) // 0 não visto, 1 livre, 2 ocupado; 4 = fechado
    const idx = (i, j, k) => (i - lo[0]) + dim[0] * ((j - lo[1]) + dim[1] * (k - lo[2]))
    const coord = (n) => [(n % dim[0]) + lo[0], (Math.floor(n / dim[0]) % dim[1]) + lo[1], Math.floor(n / (dim[0] * dim[1])) + lo[2]]
    const pos = (c) => new Vector3(a.x + c[0] * h, a.y + c[1] * h, a.z + c[2] * h)
    const heap = []
    const push = (f, n) => {
      heap.push([f, n])
      let i = heap.length - 1
      while (i > 0) {
        const p = (i - 1) >> 1
        if (heap[p][0] <= heap[i][0]) break
        ;[heap[p], heap[i]] = [heap[i], heap[p]]
        i = p
      }
    }
    const pop = () => {
      const t = heap[0]
      const u = heap.pop()
      if (heap.length) {
        heap[0] = u
        let i = 0
        for (;;) {
          let m = i
          for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c][0] < heap[m][0]) m = c
          if (m === i) break
          ;[heap[m], heap[i]] = [heap[i], heap[m]]
          i = m
        }
      }
      return t
    }
    const s = idx(0, 0, 0)
    g[s] = 0
    push(a.distanceTo(b), s)
    let fechados = 0
    const viz = []
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) if (i || j || k) viz.push([i, j, k, Math.hypot(i, j, k) * h])
    while (heap.length && fechados < 90000) {
      const [, n] = pop()
      if (estado[n] & 4) continue
      estado[n] |= 4
      fechados++
      const c = coord(n)
      const p = pos(c)
      if (p.distanceTo(b) <= 1.8 * h && livreSegmento(ctx, p, b, extra)) {
        const caminho = [b.clone()]
        for (let m = n; m >= 0; m = pai[m]) caminho.push(pos(coord(m)))
        return caminho.reverse()
      }
      for (const [i, j, k, custo] of viz) {
        const q = [c[0] + i, c[1] + j, c[2] + k]
        if (q[0] < lo[0] || q[0] > hi[0] || q[1] < lo[1] || q[1] > hi[1] || q[2] < lo[2] || q[2] > hi[2]) continue
        const m = idx(q[0], q[1], q[2])
        if (estado[m] & 4) continue
        const novo = g[n] + custo
        if (novo >= g[m]) continue
        if (!(estado[m] & 3)) estado[m] |= ctx.falta(pos(q), extra) ? 2 : 1
        if (estado[m] & 2) continue
        g[m] = novo
        pai[m] = n
        push(novo + 1.15 * pos(q).distanceTo(b), m)
      }
    }
    return null
  }

  /** A* com direção: cada passo (do tamanho do raio mínimo) vira no máximo 45°, e o caminho já sai dobrável. */
  const DIRS = []
  for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) if (i || j || k) DIRS.push([i, j, k])
  const UNIT = DIRS.map((d) => new Vector3(...d).normalize())
  const VIRA = UNIT.map((a) => UNIT.map((b, m) => [m, a.dot(b)]).filter(([, c]) => c > 0.64).map(([m]) => m))
  function buscarCurva(ctx, a, da, b, db, caixa, h, extra) {
    const lo = [0, 1, 2].map((e) => Math.floor((caixa[e] - a.getComponent(e)) / h))
    const hi = [0, 1, 2].map((e) => Math.ceil((caixa[e + 3] - a.getComponent(e)) / h))
    const livre = new Map()
    const nos = []
    const custo = new Map()
    const heap = []
    const push = (f, n) => {
      heap.push([f, n])
      let i = heap.length - 1
      while (i > 0) {
        const p = (i - 1) >> 1
        if (heap[p][0] <= heap[i][0]) break
        ;[heap[p], heap[i]] = [heap[i], heap[p]]
        i = p
      }
    }
    const pop = () => {
      const t = heap[0]
      const u = heap.pop()
      if (heap.length) {
        heap[0] = u
        let i = 0
        for (;;) {
          let m = i
          for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c][0] < heap[m][0]) m = c
          if (m === i) break
          ;[heap[m], heap[i]] = [heap[i], heap[m]]
          i = m
        }
      }
      return t
    }
    const pos = (c) => new Vector3(a.x + c[0] * h, a.y + c[1] * h, a.z + c[2] * h)
    for (let d = 0; d < 26; d++)
      if (UNIT[d].dot(da) > 0.64) {
        nos.push({ c: [0, 0, 0], d, g: 0, pai: -1 })
        push(a.distanceTo(b), nos.length - 1)
      }
    const fechado = new Set()
    const alvo = new Vector3()
    let conta = 0
    while (heap.length && conta < 40000) {
      const [, n] = pop()
      const no = nos[n]
      const chave = `${no.c},${no.d}`
      if (fechado.has(chave)) continue
      fechado.add(chave)
      conta++
      const p = pos(no.c)
      const dist = p.distanceTo(b)
      if (dist <= 2.2 * h && dist > 0.5 * h) {
        alvo.copy(b).sub(p).normalize()
        if (alvo.dot(UNIT[no.d]) > 0.7 && alvo.dot(db) > 0.7 && livreSegmento(ctx, p, b, extra)) {
          const caminho = [b.clone()]
          for (let m = n; m >= 0; m = nos[m].pai) caminho.push(pos(nos[m].c))
          return caminho.reverse()
        }
      }
      for (const d of VIRA[no.d]) {
        const c = [no.c[0] + DIRS[d][0], no.c[1] + DIRS[d][1], no.c[2] + DIRS[d][2]]
        if (c.some((v, e) => v < lo[e] || v > hi[e])) continue
        const q = pos(c)
        const g = no.g + q.distanceTo(p) + (d === no.d ? 0 : 0.25 * h)
        const k = `${c},${d}`
        if (fechado.has(k) || g >= (custo.get(k) ?? Infinity)) continue
        const seg = `${no.c}>${d}`
        let ok = livre.get(seg)
        if (ok === undefined) livre.set(seg, (ok = livreSegmento(ctx, p, q, extra)))
        if (!ok) continue
        custo.set(k, g)
        nos.push({ c, d, g, pai: n })
        push(g + 1.2 * q.distanceTo(b), nos.length - 1)
      }
    }
    return null
  }

  // ------------------------------------------------------------ traçado
  const comp = (pts) => pts.reduce((s, p, i) => (i ? s + p.distanceTo(pts[i - 1]) : 0), 0)
  const densa = (pts, passo) => {
    const out = [pts[0].clone()]
    for (let i = 1; i < pts.length; i++) {
      const n = Math.max(1, Math.ceil(pts[i].distanceTo(pts[i - 1]) / passo))
      for (let k = 1; k <= n; k++) out.push(pts[i - 1].clone().lerp(pts[i], k / n))
    }
    return out
  }
  /** Atalhos: de cada canto, o ponto mais adiante que se alcança em reta livre; os pontos `fixos` ficam. */
  function simplificar(ctx, pts, fixos, extra) {
    const out = [pts[0]]
    let i = 0
    while (i < pts.length - 1) {
      let limite = pts.length - 1
      for (let k = i + 1; k < pts.length; k++)
        if (fixos.has(pts[k])) {
          limite = k
          break
        }
      let j = i + 1
      for (let k = limite; k > i + 1; k--)
        if (livreSegmento(ctx, pts[i], pts[k], extra)) {
          j = k
          break
        }
      out.push(pts[j])
      i = j
    }
    return out
  }

  const circ = (a, b, c) => {
    const x = a.distanceTo(b), y = b.distanceTo(c), z = c.distanceTo(a)
    const d = b.clone().sub(a).cross(c.clone().sub(a)).length()
    if (d < 1e-6) return b.clone().sub(a).dot(c.clone().sub(b)) < 0 ? 0 : Infinity
    return (x * y * z) / (2 * d)
  }
  /** Reamostra a polilinha em passos iguais, mantendo os dois extremos. */
  const reamostrar = (pts, passo) => {
    const s = [0]
    for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + pts[i].distanceTo(pts[i - 1]))
    const total = s[s.length - 1]
    const n = Math.max(1, Math.round(total / passo))
    let j = 1
    return Array.from({ length: n + 1 }, (_, k) => {
      const d = (total * k) / n
      while (j < pts.length - 1 && s[j] < d) j++
      return pts[j - 1].clone().lerp(pts[j], Math.min(1, Math.max(0, (d - s[j - 1]) / (s[j] - s[j - 1] || 1))))
    })
  }
  /** Elástico de flexão: alisa os pontos onde a curva aperta o raio, sem deixar nenhum deles encostar em nada. */
  function relaxar(ctx, pts, presos, raioAlvo, extra) {
    const n = pts.length
    let janela = 4
    for (let volta = 0; volta < 1200; volta++) {
      const apertado = new Uint8Array(n)
      let algum = false
      for (let i = 1; i < n - 1; i++)
        if (circ(pts[i - 1], pts[i], pts[i + 1]) < raioAlvo) {
          algum = true
          for (let k = Math.max(1, i - janela); k <= Math.min(n - 2, i + janela); k++) apertado[k] = 1
        }
      if (!algum) return true
      if (volta % 100 === 99) janela = Math.min(24, janela + 3)
      for (let i = 1; i < n - 1; i++) {
        if (!apertado[i] || presos.has(i)) continue
        const q =
          i >= 2 && i <= n - 3
            ? pts[i - 1].clone().add(pts[i + 1]).multiplyScalar(4).sub(pts[i - 2]).sub(pts[i + 2]).divideScalar(6)
            : pts[i - 1].clone().add(pts[i + 1]).multiplyScalar(0.5)
        q.lerp(pts[i], 0.15)
        if (q.distanceTo(pts[i]) < 0.03) continue
        const f = ctx.falta(q, extra)
        if (f && f > ctx.falta(pts[i], extra)) {
          // passo menor: o ponto se encosta no que o trava
          q.lerp(pts[i], 0.8)
          const g = ctx.falta(q, extra)
          if (g && g > ctx.falta(pts[i], extra)) continue
        }
        pts[i] = q
      }
    }
    return false
  }
  /** Tira os recuos (o caminho que volta sobre si), comuns nas emendas. */
  function semRecuos(pts) {
    const out = [pts[0]]
    for (let i = 1; i < pts.length; i++) {
      while (out.length > 1 && out[out.length - 1].clone().sub(out[out.length - 2]).angleTo(pts[i].clone().sub(out[out.length - 1])) > 1.75) out.pop()
      if (pts[i].distanceTo(out[out.length - 1]) > 0.5) out.push(pts[i])
    }
    return out
  }
  /** Tira os pontos dos trechos quase retos (a curva continua a mesma). */
  function afinar(pts) {
    const out = [pts[0]]
    for (let i = 1; i < pts.length - 1; i++) {
      const a = out[out.length - 1], b = pts[i + 1]
      const ab = b.clone().sub(a)
      const t = pts[i].clone().sub(a).dot(ab) / (ab.lengthSq() || 1)
      const desvio = a.clone().addScaledVector(ab, t).distanceTo(pts[i])
      if (desvio > 0.15 || ab.length() > 45) out.push(pts[i])
    }
    out.push(pts[pts.length - 1])
    return out
  }
  const arred = (p) => [p.x, p.y, p.z].map((x) => Math.round(x * 100) / 100)
  const raioMin = (l) => L.analisar(L.curvaDe(l)).raioMin

  /** Onde a curva ainda aperta o raio: troca a vizinhança por uma Bézier livre (com um empurrão para o lado, se preciso). */
  function aparar(l) {
    const ctx = contexto(l, l.segue ? repouso : varridos)
    const reto = l.guia_mm ? Math.min(l.guia_mm, 1.5 * l.diametro_mm + 2) : 1
    const passo = Math.min(16, Math.max(5, l.raio_min_mm / 3))
    const lados = [[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]
    for (let volta = 0; volta < 14; volta++) {
      const c = L.curvaDe(l)
      const total = c.getLength()
      const f = c.getSpacedPoints(Math.max(8, Math.ceil(total / 4)))
      let pior = -1
      let menor = 0.95 * l.raio_min_mm
      for (let i = 1; i < f.length - 1; i++) {
        const x = circ(f[i - 1], f[i], f[i + 1])
        if (x < menor) [menor, pior] = [x, i]
      }
      if (pior < 0) return
      const pts = reamostrar(f, passo)
      const centro = Math.round((pior / (f.length - 1)) * (pts.length - 1))
      const nRe = Math.ceil(reto / passo)
      let feito = false
      busca: for (const w of [3, 5, 8, 12]) {
        const meia = Math.ceil((w * l.raio_min_mm) / passo)
        const i0 = centro - meia < nRe ? (l.guia_mm ? nRe : 0) : centro - meia
        const i1 = centro + meia > pts.length - 1 - nRe ? (l.guia_mm ? pts.length - 1 - nRe : pts.length - 1) : centro + meia
        if (i1 - i0 < 4) continue
        const a = pts[i0], b = pts[i1]
        const ta = (i0 ? pts[i0].clone().sub(pts[i0 - 1]) : b.clone().sub(a)).normalize()
        const tb = (i1 < pts.length - 1 ? pts[i1 + 1].clone().sub(pts[i1]) : b.clone().sub(a)).normalize()
        const d = a.distanceTo(b)
        for (const empurra of [0, 1, 2.5, 4, 7])
          for (const lado of empurra ? lados.slice(1) : lados.slice(0, 1))
            for (const k of [0.35, 0.5, 0.65]) {
              const desvio = new Vector3(...lado).multiplyScalar(empurra * l.raio_min_mm)
              const p1 = a.clone().addScaledVector(ta, d * k).add(desvio)
              const p2 = b.clone().addScaledVector(tb, -d * k).add(desvio)
              const n = Math.max(4, Math.ceil((d * 1.3) / passo))
              const meio = Array.from({ length: n - 1 }, (_, j) => {
                const t = (j + 1) / n, u = 1 - t
                return a.clone().multiplyScalar(u * u * u).addScaledVector(p1, 3 * u * u * t).addScaledVector(p2, 3 * u * t * t).addScaledVector(b, t * t * t)
              })
              const trio = [...(i0 ? [pts[i0 - 1]] : []), a, ...meio, b, ...(i1 < pts.length - 1 ? [pts[i1 + 1]] : [])]
              let ok = true
              for (let j = 1; j < trio.length - 1 && ok; j++) if (circ(trio[j - 1], trio[j], trio[j + 1]) < 1.05 * l.raio_min_mm) ok = false
              if (!ok) continue
              let prev = a
              for (const q of [...meio, b]) {
                if (!livreSegmento(ctx, prev, q, 0)) { ok = false; break }
                prev = q
              }
              if (!ok) continue
              l.modo = 'curva'
              l.pontos = [...pts.slice(0, i0 + 1), ...meio, ...pts.slice(i1)].map(arred)
              feito = true
              break busca
            }
      }
      if (!feito) return
    }
  }

  const porCaso = []
  /** Os defeitos de uma linha no estado atual: amostras que tocam peça (em repouso e nas poses) ou linha aceita. */
  function defeitos(l) {
    const a = F.amostrar(l)
    const ruim = new Uint8Array(a.p.length)
    const toques = []
    let pena = 0
    const marca = (lista, am) => {
      for (const o of lista) {
        const c = o.caixa
        const ate = am.raio + M
        for (let k = 0; k < am.p.length; k++) {
          const p = am.p[k]
          if (p.x < c[0] - ate || p.x > c[3] + ate || p.y < c[1] - ate || p.y > c[4] + ate || p.z < c[2] - ate || p.z > c[5] + ate) continue
          const d = F.distanciaA(o, p.x, p.y, p.z, ate)
          if (d >= ate - 1e-6 || F.isentaEm(am, k, o.id)) continue
          ruim[Math.min(k, ruim.length - 1)] = 1
          pena += ate - d
          if (!toques.includes(o.id)) toques.push(o.id)
        }
      }
    }
    if (l.segue) casos.forEach((c, i) => marca((porCaso[i] ??= F.naPose(F.obstaculos(malhas, [c]))), F.amostrar(l, c.poses)))
    marca(l.segue ? repouso : varridos, a)
    for (let k = 0; k < a.p.length; k++)
      if (folgaAsLinhas(l, a.p[k], a.raio) < M) {
        ruim[k] = 1
        if (!toques.includes('(linha)')) toques.push('(linha)')
      }
    return { a, ruim, toques, pena }
  }

  const ORCAMENTO_MS = 20000
  function replanejar(l) {
    const original = structuredClone(l.pontos)
    const presOriginal = L.curvaDe(l)
    const presilhasEm = l.presilhas.map((c) => presOriginal.getPointAt(c.s))
    let melhor = null
    const comeco = Date.now()
    const partida = { pontos: structuredClone(l.pontos), modo: l.modo }
    for (const [extra, h, margem, doZero, dobravel] of [[1, 10, 160], [2.5, 8, 260], [1, 1, 260, true, true], [1, 6, 200], [4, 12, 420, true], [0.5, 1.5, 300, true, true], [0.5, 5, 140], [1, 0.75, 400, true, true], [2, 10, 600, true]]) {
      if (Date.now() - comeco > ORCAMENTO_MS) break
      if (doZero) Object.assign(l, structuredClone(partida))
      const antes = defeitos(l)
      if (!antes.toques.length && raioMin(l) >= 0.95 * l.raio_min_mm) break
      const { a, ruim } = antes
      // onde a curva aperta o raio também se refaz
      {
        const c = L.curvaDe(l)
        const total = c.getLength()
        const f = c.getSpacedPoints(Math.max(8, Math.ceil(total / 4)))
        for (let i = 1; i < f.length - 1; i++)
          if (circ(f[i - 1], f[i], f[i + 1]) < 0.96 * l.raio_min_mm) ruim[Math.round((i / (f.length - 1)) * (a.p.length - 1))] = 1
      }
      const ctx = contexto(l, l.segue ? repouso : varridos)
      const n = a.p.length
      // as pontas com bocal saem retas pelo menos 1,5 diâmetro (dentro disso o traçado não muda)
      const reto = l.guia_mm ? Math.min(l.guia_mm, 1.5 * l.diametro_mm + 2) : 1
      let ini = 0
      let fim = n - 1
      while (ini < n - 1 && a.s[ini] < reto) ini++
      while (fim > 0 && a.comprimento - a.s[fim] < reto) fim--
      // trechos ruins, juntando os vizinhos
      const sobra = Math.max(70, 3 * l.raio_min_mm)
      const trechos = []
      for (let k = 0; k < n; k++) {
        if (!ruim[k]) continue
        const u = trechos[trechos.length - 1]
        if (u && a.s[k] - a.s[u[1]] < 2 * sobra) u[1] = k
        else trechos.push([k, k])
      }
      const corpo = []
      let feito = 0
      const copia = (ate) => {
        for (let k = feito; k <= ate; k++) corpo.push(a.p[k].clone())
      }
      let falhou = false
      const amostrasDe = Math.ceil(sobra / F.PASSO_MM)
      for (const [t0, t1] of trechos) {
        let i0 = Math.max(ini, t0 - amostrasDe)
        while (i0 > ini && ctx.falta(a.p[i0], extra)) i0--
        let i1 = Math.min(fim, t1 + amostrasDe)
        while (i1 < fim && ctx.falta(a.p[i1], extra)) i1++
        if (i0 < feito) i0 = feito
        if (i1 <= i0) continue
        // sai e chega na direção em que o traçado já ia (o arco da emenda precisa de reta dos dois lados)
        const avanco = (i, d) => {
          const j = Math.min(n - 1, Math.max(0, i + 2))
          const dir = a.p[j].clone().sub(a.p[Math.max(0, j - 4)]).normalize()
          for (let t = 2 * l.raio_min_mm; t >= 8; t *= 0.6) {
            const q = a.p[i].clone().addScaledVector(dir, d * t)
            if (livreSegmento(ctx, a.p[i], q, extra)) return q
          }
          return a.p[i]
        }
        const de = dobravel ? a.p[i0] : avanco(i0, 1)
        const para = dobravel ? a.p[i1] : avanco(i1, -1)
        const tangente = (i) => a.p[Math.min(n - 1, i + 2)].clone().sub(a.p[Math.max(0, i - 2)]).normalize()
        const caixa = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
        for (const p of [de, para, ...a.p.slice(i0, i1 + 1)])
          for (let e = 0; e < 3; e++) {
            caixa[e] = Math.min(caixa[e], p.getComponent(e) - margem)
            caixa[e + 3] = Math.max(caixa[e + 3], p.getComponent(e) + margem)
          }
        // no modo dobrável `h` é o passo em raios mínimos
        const rota = dobravel ? buscarCurva(ctx, de, tangente(i0), para, tangente(i1), caixa, Math.max(6, h * l.raio_min_mm), extra) : buscar(ctx, l, de, para, caixa, h, extra)
        if (!rota) {
          falhou = true
          continue
        }
        copia(i0)
        const cantos = [a.p[i0], ...simplificar(ctx, rota, new Set(), extra), a.p[i1]]
        corpo.push(...(dobravel ? rota : L.arredondarCantos(semRecuos(cantos), l.raio_min_mm * 1.3)))
        feito = i1
      }
      copia(n - 1)
      const passoCurva = Math.min(16, Math.max(5, l.raio_min_mm / 3))
      const pts = reamostrar(semRecuos(corpo), passoCurva)
      const presos = new Set([0, pts.length - 1])
      let s0 = 0
      for (let i = 1; i < pts.length; i++) {
        s0 += pts[i].distanceTo(pts[i - 1])
        if (s0 <= reto) presos.add(i)
      }
      s0 = 0
      for (let i = pts.length - 2; i >= 0; i--) {
        s0 += pts[i].distanceTo(pts[i + 1])
        if (s0 <= reto) presos.add(i)
      }
      for (const q of presilhasEm) {
        let m = 0
        for (let k = 1; k < pts.length; k++) if (pts[k].distanceTo(q) < pts[m].distanceTo(q)) m = k
        if (pts[m].distanceTo(q) < passoCurva * 2) presos.add(m)
      }
      relaxar(ctx, pts, presos, l.raio_min_mm * 1.15, Math.min(extra, 1))
      const antigos = l.pontos
      const modo = l.modo
      l.modo = 'curva'
      l.pontos = afinar(pts).map(arred)
      if (raioMin(l) < 0.95 * l.raio_min_mm) l.pontos = pts.map(arred)
      const depois = defeitos(l)
      const nota = depois.ruim.reduce((s, x) => s + x, 0) + (raioMin(l) < 0.95 * l.raio_min_mm ? 40 : 0) + (falhou ? 1 : 0)
      if (!melhor || nota < melhor.nota) melhor = { nota, pontos: structuredClone(l.pontos), modo: l.modo }
      l.pontos = antigos
      l.modo = modo
      // a próxima tentativa parte do melhor até aqui
      l.pontos = structuredClone(melhor.pontos)
      l.modo = melhor.modo
      if (!nota) break
    }
    if (melhor) Object.assign(l, { pontos: melhor.pontos, modo: melhor.modo })
    if (raioMin(l) < 0.95 * l.raio_min_mm) aparar(l)
    // as presilhas continuam no mesmo lugar: a fração do comprimento muda com o traçado
    if (JSON.stringify(original) !== JSON.stringify(l.pontos) && l.presilhas.length) {
      const c = L.curvaDe(l)
      const pts = c.getSpacedPoints(2000)
      l.presilhas.forEach((pr, i) => {
        let m = 0
        for (let k = 1; k < pts.length; k++) if (pts[k].distanceTo(presilhasEm[i]) < pts[m].distanceTo(presilhasEm[i])) m = k
        if (pts[m].distanceTo(presilhasEm[i]) < 60) pr.s = Math.round(Math.min(0.99, Math.max(0.01, m / 2000)) * 1000) / 1000
      })
    }
  }

  /** As linhas que acompanham a roda: um arqueamento (dois senos) sobre o traçado, procurado para livrar todas as poses. */
  function arquear(l) {
    const reto = l.guia_mm ? Math.min(l.guia_mm, 1.5 * l.diametro_mm + 2) : 8
    const base = F.amostrar(l)
    const pts = reamostrar(base.p, Math.min(14, Math.max(6, l.raio_min_mm / 2)))
    let s = 0
    const ss = pts.map((p, i) => (s += i ? p.distanceTo(pts[i - 1]) : 0))
    const curvaAntes = L.curvaDe(l)
    const presas = l.presilhas.map((c) => curvaAntes.getPointAt(c.s))
    const aplica = (x) => {
      l.modo = 'curva'
      l.pontos = pts.map((p, i) => {
        const t = Math.min(1, Math.max(0, (ss[i] - reto) / Math.max(1, s - 2 * reto)))
        const a = Math.sin(Math.PI * t) ** 2, b = Math.sin(Math.PI * t) * Math.sin(2 * Math.PI * t)
        return arred(new Vector3(p.x + a * x[0] + b * x[3], p.y + a * x[1] + b * x[4], p.z + a * x[2] + b * x[5]))
      })
    }
    const nota = (x) => {
      aplica(x)
      const r = raioMin(l)
      return defeitos(l).pena + (r < 0.95 * l.raio_min_mm ? 30 + (0.95 * l.raio_min_mm - r) * 5 : 0)
    }
    const antes = { pontos: l.pontos, modo: l.modo }
    let x = [0, 0, 0, 0, 0, 0]
    let n = nota(x)
    const inicial = n
    for (const passo of [80, 45, 25, 12, 6]) {
      for (let volta = 0; volta < 4 && n > 0; volta++) {
        let mudou = false
        for (let e = 0; e < 6; e++)
          for (const sinal of [1, -1]) {
            const y = [...x]
            y[e] += sinal * passo
            const m = nota(y)
            if (m < n - 1e-6) [x, n, mudou] = [y, m, true]
          }
        if (!mudou) break
      }
    }
    if (n < inicial) aplica(x)
    else Object.assign(l, antes)
    if (l.presilhas.length && n < inicial) {
      const f = L.curvaDe(l).getSpacedPoints(1000)
      l.presilhas.forEach((pr, i) => {
        let m = 0
        for (let k = 1; k < f.length; k++) if (f[k].distanceTo(presas[i]) < f[m].distanceTo(presas[i])) m = k
        pr.s = Math.round(Math.min(0.99, Math.max(0.01, m / 1000)) * 1000) / 1000
      })
    }
  }

  // ------------------------------------------------------------ em ordem: os tubos e mangueiras, os cabos, o chicote
  const pedidos = process.argv.slice(2).filter((x) => !x.startsWith('--'))
  const ordem = [...linhas].sort((a, b) => Number(chicote(a)) - Number(chicote(b)) || Number(a.tipo === 'cabo_aco') - Number(b.tipo === 'cabo_aco') || b.diametro_mm - a.diametro_mm || a.id.localeCompare(b.id))
  const pendentes = []
  for (const l of linhas) {
    const a = F.amostrar(l)
    const k = a.p.map((_, i) => i).filter((i) => a.s[i] < 85 || a.comprimento - a.s[i] < 85)
    aceitar({ ...a, p: k.map((i) => a.p[i]) })
  }
  // primeiro as que já não tocam nada
  for (const l of ordem) {
    const d = defeitos(l)
    if (!d.toques.length && raioMin(l) >= 0.95 * l.raio_min_mm) aceitar(d.a)
    else pendentes.push(l)
  }
  console.log(`${aceitas.length - linhas.length} linhas livres; ${pendentes.length} a replanejar`)
  const restantes = []
  for (const l of pendentes) {
    if (!pedidos.length || pedidos.includes(l.id)) {
      const t0 = Date.now()
      replanejar(l)
      if (l.segue && (defeitos(l).toques.length || raioMin(l) < 0.95 * l.raio_min_mm)) arquear(l)
      const d = defeitos(l)
      const r = raioMin(l)
      const ok = !d.toques.length && r >= 0.95 * l.raio_min_mm
      console.log(l.id.padEnd(28), ok ? 'ok' : `RESTA ${d.toques.join(' ')}${r < 0.95 * l.raio_min_mm ? ` raio ${r.toFixed(0)}/${l.raio_min_mm}` : ''} @${d.ruim.indexOf(1) * F.PASSO_MM}`, `${Date.now() - t0}ms`)
      if (!ok) restantes.push(l.id)
      if (process.env.DBG && !ok) {
        const c = L.curvaDe(l)
        const f = c.getSpacedPoints(Math.ceil(c.getLength() / 4))
        let n = 0
        for (let i = 1; i < f.length - 1 && n < 6; i++) {
          const x = circ(f[i - 1], f[i], f[i + 1])
          if (x < 0.95 * l.raio_min_mm) { n++; console.log('  raio', x.toFixed(1), 's', i * 4, '/', Math.round(c.getLength()), f[i].toArray().map(Math.round).join()) }
        }
        for (const t of F.toquesEntreLinhas([d.a, ...aceitas.filter((x) => x.linha.id !== l.id)], mao.feixes))
          if (t.linha === l.id && !(chicote(l) && t.outra.startsWith('chicote'))) console.log('  com', t.outra, t.folgaMm.toFixed(1), t.ponto.join(), 's', t.s)
        for (let k = 0, m = 0; k < d.a.p.length && m < 4; k += 3)
          if (d.ruim[k]) { m++; console.log('  toca s', Math.round(d.a.s[k]), d.a.p[k].toArray().map(Math.round).join()) }
      }
      aceitar(d.a)
    } else aceitar(F.amostrar(l))
  }

  // ------------------------------------------------------------ o feixe do chicote: onde os troncos correm juntos
  const am = linhas.filter(chicote).map((l) => F.amostrar(l))
  let n = 0
  for (let i = 0; i < am.length; i++)
    for (let j = i + 1; j < am.length; j++) {
      const [a, b] = [am[i], am[j]]
      const perto = a.p.map((p) => b.p.some((q) => p.distanceTo(q) < a.raio + b.raio + M))
      for (let k = 0; k < a.p.length; k++) {
        if (!perto[k]) continue
        let f = k
        while (f + 1 < a.p.length && (perto[f + 1] || perto[f + 2] || perto[f + 3])) f++
        const trecho = []
        for (let m = k; m < f; m += 2) trecho.push(a.p[m])
        trecho.push(a.p[f])
        if (trecho.length < 2) trecho.push(a.p[f].clone().add(new Vector3(0.1, 0, 0)))
        feixes.push({
          id: `chicote_${++n}`,
          nome: 'Chicote principal: troncos enfeixados na mesma fita',
          linhas: [a.linha.id, b.linha.id],
          raio_mm: 2 * (a.raio + b.raio + M),
          trecho: trecho.map((p) => [p.x, p.y, p.z].map((x) => Math.round(x * 10) / 10)),
        })
        k = f
      }
    }
  dados.feixes = [...(mao.feixes ?? []), ...feixes]

  console.log(restantes.length ? `restam ${restantes.length}: ${restantes.join(' ')}` : 'todas as linhas livres')
  if (!DRY) {
    const fim = bruto.includes('\r\n') ? '\r\n' : '\n'
    const texto = JSON.stringify(dados, null, 1).replace(/\n/g, fim) + (bruto.endsWith('\n') ? fim : '')
    if (texto !== bruto) writeFileSync(arquivo, texto)
    // só as rotas que passaram: a que sobrou com defeito é procurada de novo
    const novas = Object.fromEntries(
      linhas.filter((l) => !restantes.includes(l.id)).map((l) => [l.id, { entrada: chaves.get(l.id), modo: l.modo, pontos: l.pontos, presilhas: l.presilhas }]),
    )
    const textoRotas = JSON.stringify({ gerado_por: 'tools/planejar_linhas.mjs', rotas: novas }) + '\n'
    if (!existsSync(arqRotas) || readFileSync(arqRotas, 'utf-8').replace(/\r\n/g, '\n') !== textoRotas) writeFileSync(arqRotas, textoRotas)
  }
} finally {
  await vite.close()
}
