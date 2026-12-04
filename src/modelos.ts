/**
 * Alguns modelos são opcionais (carroceria.glb fica fora do git). Perguntar antes por HEAD evita
 * que o loader tente interpretar uma resposta ausente e suje o console.
 */

/** Um servidor com fallback de SPA (Vite) responde 200 com o index.html para arquivo que não existe. */
export function respostaEhModelo(ok: boolean, tipo: string | null): boolean {
  return ok && !tipo?.includes('text/html')
}

/** O build público não leva a carroceria escaneada nem as figuras do manual nem o catálogo GM (ver vite.publico.ts). */
export const soLocal = (url: string) => /(^|\/)(models\/carroceria\.glb$|figs(_gm)?\/|dados_gm\/)/.test(url)

const consultas = new Map<string, Promise<boolean>>()

/** Uma consulta por URL, compartilhada entre as peças. */
export function existeModelo(url: string): Promise<boolean> {
  let c = consultas.get(url)
  if (!c) {
    // no site publicado nem pergunta: o 404 só sujaria o console
    c = __PUBLICO__ && soLocal(url)
      ? Promise.resolve(false)
      : fetch(url, { method: 'HEAD' })
      .then((r) => respostaEhModelo(r.ok, r.headers.get('content-type')))
      .catch(() => false)
    consultas.set(url, c)
  }
  return c
}
