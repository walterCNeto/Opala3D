/** Busca de peça por nome, id ou número GM (PN). Só interface: a seleção e o enquadramento são do store. */
import type { Peca } from '../data'

export type Resultado = { id: string; nome: string; sistemaNome: string; pn?: string; motivo: 'id' | 'pn' | 'nome' }

const semAcento = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
const soAlfanumerico = (s: string) => semAcento(s).replace(/[^a-z0-9]/g, '')

/** Peças que casam com a consulta, as melhores primeiro. PN aceita pontos, traços e espaços (94607770, 9460.7770). */
export function buscarPecas(consulta: string, lista: Peca[], limite = 8): Resultado[] {
  const q = semAcento(consulta.trim())
  if (!q) return []
  const qId = q.replace(/\s+/g, '_')
  const qPn = soAlfanumerico(q)
  const palavras = q.split(/\s+/)
  const achados: (Resultado & { nota: number })[] = []
  for (const p of lista) {
    const id = semAcento(p.id)
    let melhor: (Resultado & { nota: number }) | null = null
    const propor = (nota: number, motivo: Resultado['motivo'], pn?: string) => {
      if (!melhor || nota > melhor.nota) melhor = { id: p.id, nome: p.nome, sistemaNome: p.sistemaNome, pn, motivo, nota }
    }
    if (id === qId) propor(100, 'id')
    else if (id.startsWith(qId)) propor(80, 'id')
    else if (id.includes(qId)) propor(60, 'id')
    if (qPn.length >= 3 && /\d/.test(qPn))
      for (const pn of [...(p.pn_gm ?? []), ...(p.pn_gm_d ?? [])]) {
        const n = soAlfanumerico(pn)
        if (n === qPn) propor(90, 'pn', pn)
        else if (n.startsWith(qPn)) propor(70, 'pn', pn)
        else if (n.includes(qPn)) propor(50, 'pn', pn)
      }
    const nome = semAcento(p.nome)
    if (palavras.every((w) => nome.includes(w))) propor(nome.startsWith(q) ? 55 : 40, 'nome')
    if (melhor) achados.push(melhor)
  }
  return achados
    .sort((a, b) => b.nota - a.nota || a.nome.localeCompare(b.nome, 'pt-BR'))
    .slice(0, limite)
    .map(({ nota: _n, ...r }) => r)
}
