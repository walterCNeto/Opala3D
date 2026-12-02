# Opala Diplomata 1989 — simulador 3D de estudo

Opala num elevador de oficina (2 colunas, carro a 1,8 m), com peças geradas no Blender
a partir de `data/parts.json` e listas de peças das vistas explodidas do manual
(`data/catalogo_pecas.json`).

## Como rodar

```bash
npm i
npm run dev      # servidor de desenvolvimento (Vite)
npm test         # vitest: validação dos dados e do opala.glb
npm run build    # checagem de tipos + build de produção
```

## Gerar peças no Blender

```powershell
blender -b -P blender/gerar_pecas.py
```

Requer Blender 5.x no PATH. O script lê `data/parts.json`, gera cada peça, exporta
`public/models/opala.glb` (glTF binário, +Y up, texturas embutidas, Draco) e grava
`"glb": "opala.glb#<id>"` e `"glb_transform": "node"` em cada peça gerada. Rode de novo
sempre que mudar a `geo` de uma peça, e depois `npm test`.

- **Formas**: há geradores para mola, amortecedor, disco, tambor, pinça, roda, cardan, bandeja e
  braços de controle, barra estabilizadora, carcaça e tampa do eixo, semiárvore, escapamento,
  ventilador, bomba d'água e alternador (com polia), volante do motor, direção em paralelogramo
  (braços planos e tirantes com terminal esférico; as juntas saem da `geo` das peças), filtro de óleo,
  bobina e pedal, cabo e garfo da embreagem. As demais peças saem como
  o primitivo de `geo` com chanfro. O mapa sistema/peça → material está no topo do script.
- **Eixos**: app (mm; x frente, y cima, +z direita, −z esquerda) → Blender (m; +X frente, +Z cima,
  +Y esquerda): `blender = (x, -z, y) / 1000`. A exportação com +Y up desfaz a troca, então no `.glb`
  a posição do node é `geo.pos / 1000` e a rotação é `geo.rot` (graus, ordem XYZ do three.js).
- **Peças `_d`**: o `.glb` já traz o node `_d` pronto (malha espelhada no script, sem escala negativa).
  Só a `_e` existe no `parts.json`; o app cria a `_d` ao expandir os espelhos e aponta `glb` para
  `opala.glb#<id>_d`.
- Um modelo externo (`glb` apontando para outro arquivo) não é sobrescrito pelo script.
- **Materiais**: PBR CC0 1K do [ambientCG](https://ambientcg.com), baixados na primeira execução para
  `blender/textures/` (cache ignorado pelo git). O decoder Draco do three.js está em `public/draco/`.

## Carroceria

```powershell
blender -b -P blender/preparar_carroceria.py
```

Converte `public/models/Opala92.glb` em `public/models/carroceria.glb` (node `monobloco`): orienta,
escala para as dimensões do veículo (a largura de 1766 mm é a da lataria; os retrovisores ficam
para fora), separa os vidros pela cor da textura original, **remove as rodas e o fundo fechado do
scan** (para não duplicar as rodas do simulador nem esconder a mecânica) e reduz para ~120 mil
triângulos. Renders de conferência saem em `blender/_check/`.

## Interferências

```powershell
blender -b -P blender/verificar_interferencias.py
```

Lê `data/parts.json`, `opala.glb` e `carroceria.glb` e grava `blender/_check/interferencias.csv`:
folga de cada peça até a chapa da carroceria (o conjunto do motor exige 30 mm sob o capô),
sobreposições de bounding box entre sistemas (`acoplada`: contato de propósito, listado no script;
`so_caixa`: as caixas se cruzam mas as malhas não; `conflito`) e peças fora do vão do motor, do
túnel ou de baixo do assoalho. Sai com código 1 se houver penetração, conflito ou peça fora do vão.
Ciclo ao mexer numa `geo`: `gerar_pecas.py` → `verificar_interferencias.py` → `npm test`.

### Motor e assoalho

- Referência vertical do motor: eixo do virabrequim (y = 403,4). Cárter 180 mm abaixo do eixo
  (150 de altura), face do cabeçote 236 acima, cabeçote 90, tampa 60. Volante, embreagem e câmbio no
  mesmo eixo. A folga que sobra (cerca de 3,4 mm) está dividida entre o cárter (y ≥ 220) e o capô.
- `assoalho` e `travessa_diant` têm geradores próprios: chapa em y = 300 com soleiras e túnel até o
  diferencial; travessa com o centro rebaixado para o cárter.

## Licença da carroceria

Os dois arquivos ficam **fora do git** até a licença do modelo ser confirmada. Sem o
`carroceria.glb`, o app mostra o placeholder (caixa) do monobloco e o teste dele é pulado.

## Uso

- Clique numa peça: outline + painel com nome, id, sistema, campos opcionais e a figura do catálogo.
- Painel esquerdo: sistemas visíveis, **explodir** (0–1), **raio-X** (monobloco/assoalho), **plano de corte em x** (-2,7 a +2,2 m; mexer no slider já liga o corte e as peças mostram o interior), **ver por baixo**.
- Ao selecionar uma peça (clique no 3D ou no item) que o plano de corte ativo corta, o plano vai para logo além dela
  e o painel avisa "corte ajustado para mostrar a peça".
- **Foco**: durante o pulso, as demais peças caem para 15% de opacidade e não recebem clique. **Isolar** (painel da
  peça) mantém o foco até **Mostrar tudo** ou Esc.
- Em raio-X a casca fica transparente e não bloqueia o clique nas peças internas.
- Nas listas de itens, os ligados a uma peça (`itens_ref`) têm o ícone **ver no 3D**: selecionam a peça,
  pulsam as ligadas (`_e` e `_d`) por 2 s, enquadram a câmera e ligam o raio-X se a carroceria as esconder.
  Itens sem peça ficam em cinza. O painel da peça tem os links "No manual: Fig. … item …".

## Figuras do manual

```powershell
python tools/extrair_figuras.py   # requer pymupdf, pillow e o PDF em refs/manuais/
```

Gera `public/figs/` (fora do git). O painel da peça mostra a miniatura da `ref_fig`; o clique abre o
visualizador (roda do mouse: zoom; arraste; duplo clique: ajustar; Esc ou ×: fechar) com a lista de
itens e busca por nome. Sem `public/figs/indice.json`, o painel avisa para rodar o script.

## Dados e convenções

- `data/parts.json` é a fonte da verdade. mm → m na cena; origem no chão, centro do entre-eixos; x frente, y cima, z esquerda; `geo.rot` em graus.
- Peças com id terminado em `_e` (e `espelhar !== false`) geram a cópia `_d` (z invertido, nome "… E" → "… D").
- `peca.itens_ref` (lista de `"fig:item"`): itens do catálogo que a peça representa; a `_d` herda os da `_e`.
- `peca.glb` (`arquivo.glb#Node`): carregado de `public/models/`; se faltar o arquivo ou o node, cai no placeholder.
  - com `glb_transform: "node"`: usa posição, rotação e escala do próprio node (é o caso do `opala.glb`);
  - sem ele: o node é ajustado à bounding box de `geo` (para modelos externos avulsos).
