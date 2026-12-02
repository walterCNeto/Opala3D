/**
 * Alguns modelos são opcionais (carroceria.glb fica fora do git). Perguntar antes por HEAD evita
 * que o loader tente interpretar uma resposta ausente e suje o console.
 */

/** Um servidor com fallback de SPA (Vite) responde 200 com o index.html para arquivo que não existe. */
export function respostaEhModelo(ok: boolean, tipo: string | null): boolean {
  return ok && !tipo?.includes('text/html')
}

const consultas = new Map<string, Promise<boolean>>()

/** Uma consulta por URL, compartilhada entre as peças. */
export function existeModelo(url: string): Promise<boolean> {
  let c = consultas.get(url)
  if (!c) {
    c = fetch(url, { method: 'HEAD' })
      .then((r) => respostaEhModelo(r.ok, r.headers.get('content-type')))
      .catch(() => false)
    consultas.set(url, c)
  }
  return c
}
