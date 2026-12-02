# Opala Diplomata 1989 — simulador 3D de estudo

Opala num elevador de oficina (2 colunas, carro a 1,8 m), com peças em placeholders
gerados a partir de `data/parts.json` e listas de peças das vistas explodidas do manual
(`data/catalogo_pecas.json`).

## Como rodar

```bash
npm i
npm run dev      # servidor de desenvolvimento (Vite)
npm test         # vitest: validação dos dados
npm run build    # checagem de tipos + build de produção
```

## Uso

- Clique numa peça: outline + painel com nome, id, sistema, campos opcionais e a figura do catálogo.
- Painel esquerdo: sistemas visíveis, **explodir** (0–1), **raio-X** (monobloco/assoalho), **plano de corte em x**, **ver por baixo**.
- Em raio-X a casca fica transparente e não bloqueia o clique nas peças internas.

## Dados e convenções

- `data/parts.json` é a fonte da verdade. mm → m na cena; origem no chão, centro do entre-eixos; x frente, y cima, z esquerda; `geo.rot` em graus.
- Peças com id terminado em `_e` (e `espelhar !== false`) geram a cópia `_d` (z invertido, nome "… E" → "… D").
- `peca.glb` (`arquivo.glb#Node`): carregado de `public/models/` e ajustado à bounding box de `geo`; se faltar o arquivo, cai no placeholder.
- Lacuna conhecida: `filtro_ar` (fig. 331), `bomba_combustivel` (327), `coletor_admissao` e `coletor_escape` (333) citam figuras ausentes do catálogo; o painel avisa e o teste as lista em `REF_FIG_PENDENTES`.
