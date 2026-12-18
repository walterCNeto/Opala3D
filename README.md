# Opala Diplomata 1989 — simulador 3D de estudo

**No ar: <https://waltercneto.github.io/Opala3D/>**

## Visão geral

Um Opala Diplomata 4 portas num elevador de oficina (2 colunas, carro a 1,8 m), para estudar onde
fica e como se chama cada peça: clique, foco, explosão, raio-X, plano de corte com seção preenchida,
motor 250 girando por dentro e a ligação com as vistas explodidas do manual de mecânica.

- `data/parts.json`: 168 peças (198 com os espelhos `_d`), em 12 sistemas;
- `data/circuitos.json` e `data/chicote.json`: os 11 circuitos elétricos do manual e os fios gerados deles;
- `data/catalogo_pecas.json`: listas de itens de 43 figuras do manual;
- `pecas_cad/`: 82 malhas paramétricas em build123d;
- `blender/`: geração dos glb das peças, da lataria própria e do cenário da oficina, preparo da carroceria escaneada e
  verificação de interferências;
- `src/`: app em React, three.js e react-three-fiber.

É um modelo de estudo: serve para localizar e identificar, não para tirar medida.

## Site publicado e versão local

| | Site (GitHub Pages) | Local |
|---|---|---|
| Peças, motor animado, corte, raio-X, quiz | sim | sim |
| Direção e suspensão em movimento, quiz de montagem | sim | sim |
| Cenário: oficina, simples ou estúdio | sim | sim |
| Capô, portas e porta-malas que abrem (lataria própria) | sim | sim |
| Lista de itens do catálogo | sim | sim |
| Carroceria própria (`lataria.glb`) | sim | sim |
| Carroceria escaneada (`carroceria.glb`) | não | sim, se o arquivo for gerado (é o padrão) |
| Figuras do manual (vistas explodidas) | não | sim, se geradas |

## Licenças

- **Código** (app, scripts, testes): [MIT](LICENSE).
- **Modelo 3D** gerado pelos scripts daqui, incluindo `opala.glb`, `opala_detalhe.glb`, `lataria.glb` e
  `oficina.glb`: [CC BY 4.0](LICENSE-MODELO.md). As texturas embutidas no `opala.glb` são CC0, do
  ambientCG; as do `oficina.glb` são geradas pelo script.
- `public/hdri/armazem.hdr`: HDRI "empty warehouse 01" 1K, do [Poly Haven](https://polyhaven.com/a/empty_warehouse_01), CC0.
- **O manual não é distribuído**: nem o PDF nem as figuras. O repositório tem só as listas de nomes e
  números de itens (`data/catalogo_pecas.json`).
- A carroceria escaneada e o modelo-fonte dela não são distribuídos nem cobertos por essas licenças.

## Como rodar

```bash
npm i
npm run dev      # servidor de desenvolvimento (Vite)
npm test         # vitest: dados, glb das peças, lataria.glb, build público e STL de pecas_cad/out
npm run build    # checagem de tipos + build local
npm run build:publico   # o build do GitHub Pages
```

## Gerar tudo, na ordem

```powershell
python pecas_cad/gerar_todas.py                  # STL das peças paramétricas que ainda não existem
python tools/lote14.py                            # peças elétricas no parts.json e data/chicote.json
python tools/lote15.py                            # peças internas da transmissão no parts.json (depois do gerar_todas)
python tools/lote15b.py                           # peças dos freios no parts.json (depois do gerar_todas)
python tools/lote15c.py                           # auxiliares do motor no parts.json (depois do gerar_todas)
blender -b -t 2 -P blender/preparar_carroceria.py     # carroceria.glb (opcional: precisa do modelo-fonte, fora do git)
blender -b -t 2 -P blender/gerar_lataria.py           # lataria.glb
blender -b -t 2 -P blender/gerar_pecas.py             # glb brutos das peças, em blender/_check/brutos/
blender -b -t 2 -P blender/gerar_oficina.py           # glb bruto do cenário
npm run otimizar-glb                                  # opala.glb, opala_detalhe.glb e oficina.glb
blender -b -t 2 -P blender/verificar_interferencias.py
.venv-cad\Scripts\python.exe tools/verificar_engrenamento.py   # as engrenagens engrenam girando (opcional)
npm test
npm run build
```

Os scripts `tools/lote4.py`, `lote5.py`, `lote6.py` e `lote7.py` só são necessários quando uma peça paramétrica
muda de tamanho: rode o do lote antes e depois do `gerar_todas.py`.

### Ordem dos geradores de dados (antes do `gerar_pecas.py`)

O `lote16b` roda **antes** do `lote18`. O `lote18` apaga do `parts.json` os sistemas que vêm depois do acabamento, e há
formas que só são medidas na volta seguinte; por isso a cadeia passa duas vezes pelo `lote19`, `lote20` e `lote21`:

```powershell
python tools/lote14.py ; python tools/lote16b.py ; python tools/lote17.py
python tools/lote18.py ; node tools/lote18_exportar.mjs ; python tools/lote18.py
python tools/lote19.py ; node tools/lote19_exportar.mjs ; python tools/lote19.py
python tools/lote20.py ; node tools/lote20_exportar.mjs ; python tools/lote20.py
python tools/lote21.py ; node tools/lote21_exportar.mjs ; python tools/lote21.py
python tools/lote16c.py                                    # precisa do acumulador_ac, criado pelo lote21
python tools/lote19.py ; node tools/lote19_exportar.mjs ; python tools/lote19.py
python tools/lote20.py --linhas ; node tools/lote20_exportar.mjs
python tools/lote21.py ; node tools/lote21_exportar.mjs ; python tools/lote21.py
python tools/lote22b.py ; node tools/lote20_exportar.mjs
python tools/lote21.py ; python tools/lote22b.py ; node tools/lote20_exportar.mjs   # caixa do acumulador_ac
```

Depois: `gerar_pecas.py`, `npm run otimizar-glb` e o verificador.

## Gerar peças no Blender

```powershell
blender -b -t 2 -P blender/gerar_pecas.py
npm run otimizar-glb
```

De onde sai a malha de cada peça, em ordem de precedência:

1. `blender/manual/<id>.blend`: feita à mão; o arquivo precisa ter um objeto chamado `<id>`, nas
   coordenadas locais da peça (m, como o node no `.glb`), e leva os próprios materiais;
2. `pecas_cad/out/<id>.stl`: CAD paramétrico (abaixo), com o material do mapa do script;
3. gerador procedural do `gerar_pecas.py`;
4. primitivo de `geo` com chanfro.

Requer Blender 5.x no PATH. O script lê `data/parts.json`, gera cada peça, exporta dois glb brutos
(glTF binário, +Y up, texturas embutidas, Draco) e grava `"glb": "<arquivo>#<id>"` e
`"glb_transform": "node"` em cada peça gerada: `opala.glb` (peças grandes, estrutura e rodas) ou
`opala_detalhe.glb` (internas do motor, fixações e peças pequenas, lista em `PECAS_DETALHE`). O
`tools/otimizar_glb.mjs` publica os dois em `public/models/`: texturas em WebP com no máximo 1024 px,
malhas quantizadas (`KHR_mesh_quantization`; a escala fica num filho `<node>__q`, para o node manter a
transformação de `geo`) e Draco. O arquivo de detalhe não repete as texturas: o app usa os materiais
do principal, pelo nome. Rode os dois comandos sempre que mudar a `geo` de uma peça, e depois
`npm test`.

- **Formas**: há geradores para mola, amortecedor, disco, tambor, pinça, roda, cardan, bandeja e
  braços de controle, carcaça e tampa do eixo, semiárvore, ventilador, bomba d'água e alternador (com polia), volante do motor, direção em paralelogramo
  (braços planos e tirantes com terminal esférico; as juntas saem da `geo` das peças), filtro de óleo,
  bobina e pedal, cabo e garfo da embreagem. As demais peças saem como
  o primitivo de `geo` com chanfro. O mapa sistema/peça → material está no topo do script.
- **Eixos**: app (mm; x frente, y cima, +z direita, −z esquerda) → Blender (m; +X frente, +Z cima,
  +Y esquerda): `blender = (x, -z, y) / 1000`. A exportação com +Y up desfaz a troca, então no `.glb`
  a posição do node é `geo.pos / 1000` e a rotação é `geo.rot` (graus, ordem XYZ do three.js).
- **Peças `_d`**: o `.glb` já traz o node `_d` pronto (malha espelhada no script, sem escala negativa).
  Só a `_e` existe no `parts.json`; o app cria a `_d` ao expandir os espelhos e aponta `glb` para
  `<arquivo>#<id>_d`.
- Um modelo externo (`glb` apontando para outro arquivo) não é sobrescrito pelo script.
- **Materiais**: PBR CC0 1K do [ambientCG](https://ambientcg.com), baixados na primeira execução para
  `blender/textures/` (cache ignorado pelo git). O decoder Draco do three.js está em `public/draco/`.

## Peças paramétricas (build123d)

```powershell
python -m venv .venv-cad                                      # uma vez
.\.venv-cad\Scripts\python.exe -m pip install -r pecas_cad\requirements.txt
python pecas_cad/gerar_todas.py                               # gera só os pecas_cad/out/<id>.stl que faltam
python pecas_cad/gerar_todas.py --pecas radiador,pinca_e      # regenera essas (depois de mudar o script)
blender -b -P blender/render_cad.py                           # 3 vistas de cada uma em blender/_check/cad/
```

O build123d fica num venv próprio porque no Anaconda base ele trocaria o numpy 1.x pelo 2.x,
quebrando pandas, numba e outros. O `gerar_todas.py` acha o venv sozinho. Cada peça roda num subprocesso,
encerrado se passar de 120 s (`--tempo`) ou se a memória livre cair abaixo de 1,5 GB. Quem já tem STL não é
refeito: ao mudar um script, uma biblioteca `_*.py` ou um `data/*.json` lido por eles, use `--pecas`.

- Freios por dentro: cotas e traçados em `data/freios.json`, lidos por `pecas_cad/_freios.py`,
  `tools/lote15b.py` e `src/freios.ts` (as pressões são estimativa didática).

- Um script por malha (os arquivos sem `_` de `pecas_cad/`), com os parâmetros no topo e a figura e
  os itens do catálogo na docstring; utilitários em `pecas_cad/_comum.py` e cotas do motor (cilindros,
  válvulas, distribuição, dutos, plano da correia) em `pecas_cad/_motor.py`.
- `"malha": "pistao"` no `parts.json` faz várias peças usarem o mesmo STL (pistões e bielas).
  `"instancias"` é uma peça só com várias cópias (válvulas, molas, balancins, tuchos, varetas, velas):
  o STL é de um elemento, o `.glb` tem um filho por cópia e o app anima cada um.
- Os STL saem em mm no referencial local de `geo`, um sólido manifold por peça (o export falha se não
  for); os conjuntos de elementos soltos (`cabos_vela`, `mangueiras`) declaram `VARIOS_SOLIDOS = True` e
  cada sólido é validado. `pecas_cad/out/` fica fora do git: **rode o `gerar_todas.py` antes do `gerar_pecas.py`**, senão
  essas peças voltam ao gerador procedural ou ao primitivo.
- O envelope é a forma de `geo`, ou `geo.envelope` (`dim` e `centro` locais) quando a peça passa muito
  dela, como a carcaça do eixo ou a caixa de direção. Se um lado da malha diferir mais de 5% do envelope, o `gerar_pecas.py`
  escala aquele eixo.
- Frente do motor e suspensões (carburador, distribuidor, cabos de vela, radiador, mangueiras,
  cilindro-mestre, servo-freio, bandejas, ponta de eixo e braços traseiros): `python tools/lote5.py`
  antes e depois do `gerar_todas.py`.
- Fechamento (tanque, bateria e cabos, barra estabilizadora dianteira, escapamento depois do coletor e
  suportes): `python tools/lote6.py` antes e depois do `gerar_todas.py`. O traçado do escapamento está
  em `pecas_cad/_escape.py`; ele corre todo pelo lado esquerdo.
- Longarinas e assoalho traseiro: `python tools/lote7.py` antes e depois do `gerar_todas.py`. O traçado
  está em `pecas_cad/_estrutura.py`, que o `gerar_pecas.py` também lê (suporte do braço intermediário).
- A estrutura (longarinas, travessa dianteira, assoalhos) e as chapas de suporte presas às longarinas
  saem em `fundo_grafite`. Nas malhas CAD da barra estabilizadora e dos suportes do escapamento, as
  faces das chapas são escolhidas por região (`CHAPAS_SUPORTE` no `gerar_pecas.py`): se elas mudarem de
  lugar, ajuste as regiões.
- `"estimado": true` marca a forma sem figura numerada no manual; o painel da peça avisa.

## Motor: interior e animação

"Girar motor" (10 a 300 rpm de demonstração) ou o slider do virabrequim movem o conjunto: pistões e
bielas pela cinemática biela-manivela, comando a meia rotação, válvulas pelos ressaltos, com o tempo
de cada cilindro na ordem 1-5-3-6-2-4 e o clarão na vela que explodiu. As funções puras estão em
`src/motor.ts` (testes em `tests/motor.test.ts`).

Para ver por dentro, use o corte **longitudinal (z)** em 0. Por padrão o corte poupa as peças móveis,
que aparecem inteiras. Com **Seção preenchida** (ligada por padrão) as faces cortadas saem maciças, na
cor do material e com hachura diagonal (`src/secao.ts` e `src/Secoes.tsx`, por stencil; a carroceria
fica de fora). Desligue se a taxa de quadros cair em vídeo integrado.

O manual não dá o comprimento da biela, o diagrama de válvulas, o levante nem a posição do comando:
os valores em `veiculo.motor` do `parts.json` são estimativas para o modelo. As peças do lote são
criadas por `python tools/lote4.py` (rodar antes e depois do `gerar_todas.py`, que acerta os
envelopes pelas malhas).

## Carrocerias

O seletor **Carroceria: escaneada / própria** do painel troca a malha do monobloco; raio-X, corte,
foco e clique valem nas duas. Se o `carroceria.glb` existir, a escaneada é o padrão; sem ele, a própria.

### Própria (`lataria.glb`)

```powershell
blender -b -t 2 -P blender/gerar_lataria.py
```

Casca estilizada de sedã 4 portas da linha 88+, gerada só a partir das cotas de `data/parts.json`
(comprimento, largura, altura, entre-eixos, balanços e rodas) e das curvas do próprio script; nenhuma
malha vem de outro modelo. O corpo é um loft de seções transversais e a cabine uma gaiola de colunas,
alisados por subdivisão com vincos; depois vêm o recorte das caixas de roda, os paralamas internos, os
adornos e um interior simples (assoalho, painel, dois bancos inteiriços e chapeleira). O node
`monobloco` tem os filhos `lataria`, `janelas` (translúcidas), `vidros` (fundos escuros e espelhos),
`cromados`, `borrachas` (protetor lateral, juntas e ponteiras dos para-choques),
`caixas_roda` e `interior`, com ~37 mil triângulos (o script falha acima de 45 mil). Faróis, faroletes,
lanternas, faróis de ré e luz da placa são nodes à parte, com o id da peça elétrica. O volante é a peça
do simulador. Os paralamas internos têm um vão atrás do pneu, por onde passam braços e eixo; as rodas não
esterçam no simulador, então não há folga para esterço. Renders de conferência saem em `blender/_check/lataria_*.png`. A malha é versionada.

#### Aberturas

Capô, tampa do porta-malas e as quatro portas são nodes filhos do `monobloco`, com a origem na
dobradiça (portas na coluna da frente de cada uma, capô na base do para-brisa, tampa na base do
vigia); nome, eixo e ângulo de cada uma estão em `data/aberturas.json`, lido pelo script, pelo app e
pela verificação de interferências. No app: clique na abertura e use **Abrir/fechar** no painel, ou
**Alt+clique** nela; **Abrir capô** e **Abrir tudo** ficam nos controles. Com o capô aberto o motor
aparece (e o clarão das velas também) sem raio-X. Com o elevador ligado as portas dianteiras abrem só
28°, por causa das colunas; com o carro no chão (`graus_chao`) vão a 60°, e para o elevador voltar a
subir elas primeiro recolhem. Na carroceria escaneada, de malha única, os botões ficam desativados.

### Escaneada (`carroceria.glb`, só local)

```powershell
blender -b -P blender/preparar_carroceria.py
```

Converte `blender/fontes/Opala92.glb` em `public/models/carroceria.glb` (node `monobloco`):

1. orienta e escala para as dimensões do veículo (a largura de 1766 mm é a da lataria; os
   retrovisores ficam para fora);
2. separa os vidros pela cor da textura original;
3. remove o miolo das rodas e o fundo fechado do scan, para não duplicar as rodas do simulador nem
   esconder a mecânica, e reduz a malha;
4. alisa a ondulação dos painéis grandes (bi-laplaciano); vincos, frestas, molduras, a divisa do
   vidro e a faixa do friso lateral ficam parados, e o capô quase não desce, por causa da folga do motor;
5. recorta as caixas de roda numa curva contínua e dobra a borda para dentro.

O resultado tem ~118 mil triângulos. O alisamento reduz a ondulação miúda do scan; os amassados
largos das portas e do capô continuam visíveis. Renders de conferência saem em `blender/_check/`.

## Interferências

```powershell
blender -b -t 2 -P blender/verificar_interferencias.py
```

Lê `data/parts.json`, os dois glb das peças e a carroceria (a própria, a em painéis e, se existir, a escaneada, uma de cada
vez; `-- --corpo=lataria` confere só uma) e grava `blender/_check/interferencias_<corpo>.csv`:
folga de cada peça até a chapa da carroceria (o conjunto do motor exige 30 mm sob o capô),
sobreposições de bounding box entre sistemas (`acoplada`: contato de propósito, listado no script;
`so_caixa`: as caixas se cruzam mas as malhas não; `conflito`) e peças fora do vão do motor, do
túnel ou de baixo do assoalho (o cardã e o escapamento, pelas malhas do túnel). Na lataria própria, gira cada abertura em oito passos até o fim do
curso e não aceita que cruze uma peça.

**Movimento** (só na lataria própria, que tem as caixas de roda): `tools/poses_chassi.mjs` calcula com
`src/chassi.ts` as poses do volante (batentes, meio e centro) combinadas com cada roda nos extremos e no
meio do curso (94 casos), e o script acusa `colide` quando duas peças, ou uma peça e a carroceria, passam
a se cruzar sem se cruzar em repouso (juntas de propósito saem como `articulada`). Para zerar a varredura
mudaram as caixas de roda internas, a travessa dianteira, a barra estabilizadora, a perna da caixa de
direção, a altura da barra lateral e os limites: roda de dentro em 33°, curso de −40 a +70 mm na frente e
de −50 a +60 mm atrás.

Sai com código 1 se houver penetração, conflito, colisão em movimento ou peça fora do vão. Precisa do
Node (`npm i`) para as poses.
Ciclo ao mexer numa `geo`: `gerar_pecas.py` → `npm run otimizar-glb` → `verificar_interferencias.py` →
`npm test`.

### Carroceria em painéis do catálogo (lote 17)

Na lataria própria, a carroceria é dividida em 75 painéis (45 ids; cada "E" tem o "D" espelhado) nas seções do catálogo que
valem para o R69 (Carroceria, Painel dianteiro, Painel traseiro e assoalho, Armação do assoalho, Teto, Painel lateral
e estrutura interna, Grade e para-lama, Capuz, Tampa do porta-malas, Portas dianteira e traseira de 4 portas).
Cada painel é um objeto à parte com id, espessura de chapa estimada (`espessura_mm`), `estimado: true`, o modo de
junta (`soldado`, `aparafusado`, `articulado`) e, quando o catálogo dá um número só para o item e o lado, `pn_gm`.
Os vidros, cromados e borrachas continuam no `monobloco` do `lataria.glb`, que na lataria própria só mostra isso.

```powershell
.venv-cad/Scripts/python pecas_cad/carroceria/gerar_estrutura.py       # estrutura simples (build123d) -> pecas_cad/out_carroceria/
blender -b -t 2 -P blender/segmentar_lataria.py -- --dump              # corta o lataria.glb e escreve lataria_paineis.glb
python tools/lote17.py                                                 # liga os painéis ao parts.json e à aberturas.json
```

- `data/paineis.json` é a fonte: contornos de corte (planos e retas de junção, em mm), a região de cada painel
  (faixas de eixo, lados do contorno, máscara dos furos de porta), espessura, junta, PN e o caminho da vista explodida.
- `blender/segmentar_lataria.py` corta a malha do `lataria.glb` nesses planos (a divisa cai na linha de junção),
  espelha o lado E para o D, dá espessura para dentro (`solidify` com aba de solda de 10 mm) e monta a estrutura
  interna das portas, do capô e da tampa como balde deslocado da pele. A estrutura do assoalho, o painel
  corta-fogo, os reforços das portas, as dobradiças e as fechaduras vêm do build123d. Saem
  `public/models/lataria_paineis.glb` (~530 kB, Draco, no git: não passa de 1 MB) e `data/paineis_medido.json`
  (caixa, área da pele e volume de cada painel).
- **Volume** aqui é área da pele × espessura estimada: a lataria é uma casca aberta, sem volume próprio. A área dos
  painéis fica a 0,1 % da original e o volume de chapa a menos de 5 %; os testes conferem as duas.
- **Desmontar** (botão no painel de qualquer peça da carroceria): cada painel sai pelo caminho de
  `explode` (portas e capô soltam dobradiças e fechadura, laterais e teto se afastam), com o número do item da
  figura. O painel de uma peça soldada avisa que só sai cortando os pontos de solda.
- Abertura: os painéis de porta, capô e tampa giram em torno do pivô de `data/aberturas.json`; Alt+clique em um deles abre e fecha.
- A carroceria escaneada não tem painéis: o `monobloco` volta e os painéis somem.
- `-- --corpo=paineis` em `blender/verificar_interferencias.py` confere os painéis como carroceria: sem penetração das peças,
  portas, capô e tampa abertos em oito passos, vista explodida sem cruzamentos novos e o movimento do chassi. O pedal,
  a coluna de direção e o cabo da embreagem atravessam o painel corta-fogo pelos furos com coifa dele (desde o lote 18
  não saem mais como `na_chapa`); o chicote e o interruptor da porta passam pelo furo da estrutura interna (`acoplada`). O chicote do vidro elétrico sai
  da porta por um furo cortado na chapa de dentro (`furos` em `data/paineis.json`), com passa-fio; motor, máquina e chicote
  ficam a 5 mm ou mais da chapa e do vidro. A máquina é esquemática (os braços não chegam à borda do vidro), e o vidro
  plano baixado em linha reta atravessa a chapa de dentro e o reforço: é a única sobreposição dele aceita como simplificação.
- `tests/paineis.test.ts` confere ids, espelhamento (no parts.json e no glb), espessura, envoltória, cobertura da lataria,
  pivôs, vista explodida e, havendo o catálogo, que todo `pn_gm` existe e aplica ao carro.

### Acabamento externo, túnel do assoalho e desmontar a carroceria (lote 18)

```powershell
node tools/lote18_furos.mjs      # seção (e curso) das peças que atravessam o corta-fogo -> data/corta_fogo_furos.json
.venv-cad/Scripts/python pecas_cad/carroceria/gerar_estrutura.py painel_corta_fogo tunel_assoalho   # túnel, travessas e furos
blender -b -t 2 -P blender/segmentar_lataria.py -- --dump ; python tools/lote17.py
node tools/lote18_malhas.mjs     # contornos e âncoras da lataria -> data/acabamento_malhas.json
python tools/lote18.py ; node tools/lote18_exportar.mjs ; python tools/lote18.py   # formas, medidas, parts.json (duas voltas)
blender -b -t 2 -P blender/verificar_interferencias.py -- --corpo=paineis
```

- **Túnel e travessas.** `tunel_assoalho` é uma capa de chapa por fora do túnel do assoalho (x −930..638); as cinco
  travessas passam por cima dela, simétricas em z. (Desde o lote 19 o cardã corre dentro do túnel e o escapamento ao
  lado dele, conferidos pelas malhas em `verificar_tunel`; as regras de vão de x fixo saíram de `regras_vao`.)
- **Corta-fogo.** Os furos da coluna, do cabo e do pedal saem da seção real das peças no plano da chapa (o do pedal
  cobre as poses a fundo, por isso é um oblongo alto); cada um tem uma coifa de borracha (`coifa_*`).
- **Procedural.** As 44 peças do sistema `acabamento` (e as luminárias que já existiam) não têm glb: `Peca.forma` aponta
  uma entrada de `data/acabamento.json`, e `src/acabamento_geom.ts` constrói a geometria (varredura de perfis ao longo dos
  contornos de `acabamento_malhas.json`, casca de vidro, caixas, revoluções) no navegador e no node, igual. Os dados
  carregam sob demanda (`src/acabamento.ts`); só valem na lataria própria. `blender/_check/acabamento_ext.glb`, só para
  o verificador, sai de `tools/lote18_exportar.mjs`.
- **Vidros.** Espessura de 3 a 6 mm, material transparente esverdeado. Os das portas descem com a máquina de vidro:
  automático com a porta aberta (modo Abrir) ou pelo botão "Baixar o vidro" do painel da peça (`src/useVidros.ts`).
- **PN.** Só entra `pn_gm` quando o catálogo dá um número só para o item e o lado, sempre com `estimado: true`; os
  vidros com versões incolor, verde e de substituição ficam sem número.
- **Desmontar a carroceria.** Botão "Desmontar a carroceria" no painel de qualquer painel da carroceria: sai em quatro
  etapas (portas, capô e tampa; para-lamas e frente; laterais e teto; assoalho e estrutura interna); o painel diz em
  qual etapa sai. O controle Explodir afasta os painéis do centro do sistema (`deslocamentoExplodir`).
- `tests/acabamento_ext.test.ts` confere ids, espelhamento, vidros, perfis fechados, circuitos, etapas, travessas e PN.
- **Peças que seguem o painel (`hospedeiro`, lote 19).** Vidros, borrachas, frisos, maçanetas, lanternas e o forro do interior
  apontam o painel em que estão presos: herdam dele a etapa do Desmontar e o caminho da vista explodida, e o controle
  Explodir os leva junto (`herdarDoHospedeiro` em `src/data.ts`). Uma peça pode trazer o `explode` próprio (o forro da porta
  vai menos longe que a estrutura, para não cruzar o vão da porta).

### Interior, cardã no túnel e câmera de captura (lote 19)

```powershell
node tools/lote19_malhas.mjs     # altura de baixo do teto numa grade -> data/interior_malhas.json (forro do teto)
python tools/lote18.py           # aplica os hospedeiros em parts.json (apaga o bloco interior: rode o lote19 depois)
python tools/lote19.py ; node tools/lote19_exportar.mjs ; python tools/lote19.py   # formas, limites, parts.json (duas voltas)
blender -b -t 2 -P blender/verificar_interferencias.py -- --corpo=paineis
node tools/capturar.mjs capturas/lote19                          # 3 capturas 1280x720 (Chrome headless pelo CDP)
```

- **Peças.** O sistema `interior` tem 41 peças-base (57 com o lado D), todas procedurais como as do lote 18
  (`data/interior.json`, `src/acabamento_geom.ts`): painel (almofada em casca, moldura/capuz, quatro mostradores, aro e
  luzes-espia, reostato), comandos de ar-condicionado, rádio genérico (sem marca), cinzeiro, porta-luvas com tampa,
  console, alavanca de câmbio MY6 (coifa e manopla), freio de estacionamento no assoalho, bancos dianteiros (assento,
  encosto, apoio de cabeça e trilhos) e traseiro, cintos retráteis e fechos, forro do teto (`grade` que segue a curvatura do
  teto medida na lataria), painéis de porta com descansa-braço, puxador, trava e manivela, colunas, lateral traseira,
  porta-pacotes, carpete em tiras (acompanha o túnel), pára-sóis, retrovisor interno, alças e lente da luz de cortesia.
  Só aparecem na lataria própria; `lataria.glb` ainda traz o interior de reserva (piso, painel e dois bancos), que o app não
  mostra e o verificador ignora.
- **Funcionamento.** Cada grupo animado tem `anim` (`src/interior_transf.ts`; fontes em `src/interior.ts`): o conta-giros
  segue a rotação do motor (3000 rpm no meio do arco de 270°, fundo de escala 6000), o velocímetro a velocidade estimada
  (rotação ÷ relação da marcha × diferencial 2,73 × perímetro do pneu), temperatura e combustível só leem com a chave ligada
  (circuitos D e C); as luzes-espia acendem pelos passos de `circuitos.json` (óleo A, carga M, luz alta F, setas H piscando
  a 1,5 Hz, iluminação E, luz de cortesia G com porta aberta); a manivela gira 5 voltas enquanto o vidro da porta (lote 18)
  desce; o banco corre ±70 mm e reclina até 30°; o porta-luvas abre 75°; o freio de mão e a alavanca de câmbio andam.
  Painel "Interior" na barra lateral: vistas, chave, luzes, seta, combustível, banco, porta-luvas, freio de mão e manivelas.
- **Vistas.** "Vista do motorista" (olho em x −150, y 1215, z −385, olhando o quadro), "Vista do painel" (de perto) e "Vista do
  banco traseiro" (x −980, y 1140, z 0, olhando os bancos da frente e o console), em `src/vistas.ts`.
- **Câmera de captura.** Preset `captura` (`vistaCaptura`): elevador abaixado, carro no chão, câmera a 1,2 m de altura e 7,2 m
  do centro, a 38° da frente pelo lado do motorista, carro inteiro enquadrado em 16:9 mesmo com as portas abertas. Em DEV:
  `window.__estado.interior.getState().irParaVista('captura')`. `tools/capturar.mjs` usa os presets, sobe o `vite` e um
  Chrome headless com perfil temporário e encerra só o que abriu.
- **Cardã e escapamento.** O eixo do cardã coincide com o do túnel (Δz = 0), com 77 mm de folga em y sob o topo; o escapamento
  passa à esquerda da capa do túnel. `verificar_tunel` confere isso pelas malhas (alinhamento, cruzamento, folga) e substituiu
  as regras `dentro do túnel`, `à esquerda do túnel` e `lado esquerdo` de `regras_vao`, que usavam intervalos de x fixos.
- **Verificação.** `verificar_interior` põe cada peça em 10 poses (repouso, banco nos quatro extremos, porta-luvas aberto,
  freio puxado, alavanca nos cantos, vidros baixados), com as portas a 50% e 100% e na vista explodida; resultado: 0
  penetrações, 0 conflitos. As `acopladas` são juntas de propósito (forro colado na coluna, apoio de cabeça no encosto,
  chicote atrás do revestimento, parafuso do teto atravessando o forro), listadas em `INTERIOR_ACOPLADO`.
- **PN.** `pn_gm` só onde o catálogo dá um número para o item (velocímetro, tacômetro, indicadores, moldura, aro, console,
  manopla, retrovisor...); peças em várias cores (almofada, forro, tampa do porta-luvas, tapete) ficam sem número.
- `tests/interior.test.ts` confere ids, espelhamento, ponteiros (a geometria gira para onde o valor manda), luzes-espia,
  cardã no túnel, hospedeiros e explodido, PN e que nada do catálogo vai nos dados.

### Mecânica restante (lote 20)

```powershell
python pecas_cad/gerar_todas.py --pecas compressor_ar,polia_compressor_ar,embreagem_compressor_ar,bomba_direcao_hidraulica,polia_bomba_direcao,camara_termostato,valvula_termostatica,corpo_camara_termostato,reservatorio_expansao,mangueiras
python tools/lote20.py ; node tools/lote20_exportar.mjs ; python tools/lote20.py --linhas   # formas, limites, parts.json e linhas.json
$env:NAO_GRAVAR_PARTS=1 ; blender -b -t 2 -P blender/gerar_pecas.py ; npm run otimizar-glb
node tools/poses_chassi.mjs blender/_check/poses_chassi.json ; blender -b -t 2 -P blender/verificar_interferencias.py -- --corpo=paineis
node tools/capturar.mjs capturas/lote20                          # 3 capturas 1280x720 (suspensão por baixo, escapamento, cofre)
```

- **Peças.** Seis sistemas novos: `susp_tras_borrachas` (batente, isoladores de mola, buchas de amortecedor, dos braços e da barra
  lateral), `arrefecimento` (defletor, tampa e coxins do radiador, câmara, válvula e corpo do termostato, reservatório de expansão),
  `escapamento_fixacao` (junta, suspensor, cinta e braçadeira em U), `combustivel` (boia com haste, medidor, gargalo, tampa, filtro),
  `ar_condicionado` (compressor com polia e embreagem, suporte, correia, condensador, secador, evaporador, caixas, ventilador e tubo
  de expansão) e `direcao_hidraulica` (bomba, polia, suporte, reservatório, correia). Nove peças usinadas/fundidas vêm de STL
  (`pecas_cad/`, build123d); as demais são procedurais (`data/mecanica20.json`, mesma geometria do lote 18/19). As mangueiras do radiador
  foram refeitas: a superior sai da câmara nova e a inferior passa por cima do compressor.
- **Funcionamento** (`src/mecanica20.ts`, `src/poses_mecanica20.ts`). O termostato abre com a temperatura do 16c (82 a 94 °C): a válvula
  sobe 9 mm e o fluxo das mangueiras passa do circuito curto (by-pass) para o radiador. O botão do A/C do painel "Interior" (o mesmo
  interruptor do painel "Linhas") acopla a embreagem (o prato anda 3 mm) só com o motor girando; então gira o rotor do compressor e o
  fluido circula nas linhas do 16c. As polias giram com o motor. A haste da boia gira de −38° a 34° com o nível do tanque e o ponteiro
  do combustível (lote 19) lê esse ângulo. A suspensão traseira (poses do lote 15) leva as buchas das pontas do eixo; o cabo do freio
  de estacionamento e o respiro do diferencial seguem o eixo.
- **Catálogo (o que não se aplica ou não existe).** Não há barra Panhard separada: a `barra_lateral` (barra do eixo traseiro) faz o
  papel. A embreagem do ventilador não se aplica (a seção só traz o cubo da polia; o ventilador é fixo) e o catalisador também não.
  Tanque e medidor trazem dois números cada e ficam sem `pn_gm`; filtro de combustível, tanque de expansão e tampa do bocal não estão
  no catálogo (estimados, sem número). O A/C do catálogo tem acumulador e tubo de orifício, não secador/válvula de expansão; o
  `filtro_secador` didático do 16c foi removido no lote 21 (acumulador na sucção, tubo de orifício no líquido).
- **Verificação.** `verificar_mecanica20` põe as peças procedurais paradas, em cada pose (boia vazia e cheia, ventilador), com a suspensão
  traseira nos extremos, com a válvula aberta e a embreagem acoplada, e na vista explodida (que o `tools/poses_chassi.mjs` reproduz);
  resultado: 0 penetrações, 0 conflitos. Os contatos de propósito (borracha na mola, junta no coletor, correia nos canais, caixa do
  evaporador no corta-fogo) estão em `ACOPLADAS`.
- `tests/mecanica20.test.ts`: ids únicos e espelhamento E/D, braços mantendo o comprimento, termostato (82/94 °C), compressor só com A/C
  ligado, ponteiro seguindo a boia, PN no catálogo (se existir) e que nada privado vai nos dados.

### Motor e assoalho

- Referência vertical do motor: eixo do virabrequim (y = 403,4). Cárter 180 mm abaixo do eixo
  (150 de altura), face do cabeçote 236 acima, cabeçote 90, tampa 60. Volante, embreagem e câmbio no
  mesmo eixo. A folga que sobra (cerca de 3,4 mm) está dividida entre o cárter (y ≥ 220) e o capô.
- As polias do virabrequim, da bomba d'água e do alternador têm o canal no mesmo plano (x = 1562) e a
  `correia` é gerada a partir delas (`POLIAS` em `_motor.py`). Ao mudar uma polia, regenere a correia e
  confira a `geo` dela.
- `assoalho` e `travessa_diant` têm geradores próprios: chapa em y = 300 com soleiras e túnel até o
  diferencial; travessa com o centro rebaixado para o cárter.

## O que vem do manual e o que é estimado

O manual dá os nomes, os itens numerados, a disposição dos conjuntos e a ficha do veículo e do motor
(`veiculo` no `parts.json`). Ele **não dá as cotas das peças**: tamanhos e posições no modelo são
estimativas ajustadas para as peças caberem entre si e dentro da carroceria.

**Com item numerado no manual** (`itens_ref`: nome e identificação vêm da figura; o painel liga a
peça ao item):

- motor: bloco, cabeçote, tampa, cárter, virabrequim, polia, volante, pistões, bielas, comando,
  engrenagens da distribuição, válvulas, molas, balancins, tuchos, varetas, velas, cabos de vela,
  distribuidor, bobina, carburador, filtro de ar, filtro de óleo, bombas d'água e de combustível,
  ventilador, correia, radiador, alternador, motor de partida e cabo terra (Fig. 324 item 24; o
  caminho dele até a bateria é aproximado);
- coletores de admissão e escapamento;
- transmissão: embreagem, garfo, pedal, cabo, câmbio, alavanca e cardã;
- direção: caixa, coluna, volante, braços e tirantes;
- suspensões: travessa, braços, pivôs, ponta de eixo, limitador, molas e amortecedores traseiros,
  barra lateral;
- eixo traseiro e freios: carcaça, diferencial, tampa, semiárvores, pinça, tambor, cilindro de roda,
  cilindro-mestre e cabo do freio de estacionamento.

**Forma estimada, sem figura numerada** (`estimado: true`; o painel avisa):

- tanque de combustível;
- bateria e cabo positivo;
- barra estabilizadora dianteira;
- longarinas e assoalho traseiro;
- tubo dianteiro, silenciador, tubo traseiro, ponteira e suportes de borracha do escapamento;
- servo-freio;
- mangueiras do radiador.

**Sem ligação com item do catálogo** (forma genérica ou de scan): monobloco, assoalho, molas e
amortecedores dianteiros, discos dianteiros e rodas.

**Valores estimados do motor** (`veiculo.motor`): comprimento da biela, diagrama de válvulas, levante
e posição do comando.

## Desempenho

Medido em 02/12/2026 na máquina de desenvolvimento: Intel HD Graphics 520 integrada (Direct3D 11),
i7-6600U, Chrome headless com a GPU real, 1366 × 700, vsync desligado, carro inteiro com todos os
sistemas (~1,10 milhão de triângulos e ~250 chamadas de desenho; com a seção preenchida, ~1,55 milhão
e ~345). Mediana do tempo de quadro, em ms:

| Vista | Sem corte | Corte sem seção | Corte com seção |
|---|---|---|---|
| inicial | 9,5 | 8,7 | 13,5 |
| lado (corte z) | 11,2 | 11,3 | 18,9 |
| por baixo | 15,0 | 12,6 | 24,5 |
| motor de perto | 14,9 | 20,4 | 27,4 |
| traseira | 9,1 | 8,9 | 15,3 |

Todas as medianas abaixo de 33 ms, então nenhuma otimização foi aplicada. Forçando a sincronia com a
GPU a cada quadro (`readPixels`, um limite superior mais duro), o pior caso dá 33,0 ms. A folga é pequena no pior caso: no
motor de perto com seção o percentil 90 chegou a 39,6 ms. Se precisar, o primeiro candidato é um LOD
do radiador (60 mil triângulos) ou desligar a **Seção preenchida**.

**Fixadores** (06/12/2026, mesma máquina: Intel UHD Graphics 630 com a GPU real, Chrome headless, 1280 × 720, vsync
desligado, `readPixels` a cada quadro, câmera girando, servidor de desenvolvimento, oficina). 253 fixadores em 45
tipos e medidas somam ~45 chamadas de desenho e ~27 mil triângulos. Mediana do tempo de quadro com os fixadores
visíveis / escondidos, em ms (duas repetições): inicial 17,2 / 16,6; motor de perto 18,6–20,9 / 17,7; roda e freio
18,2–18,4 / 17,4; por baixo 23,6–24,0 / 22,7. O custo é de ~0,5 a 3 ms e o pior p90 foi 28,4 ms: dentro dos 33 ms,
então não há LOD. Com outros programas disputando a GPU o quadro todo sobe (43–54 ms em outra rodada, com ou sem
fixadores), mas a diferença continua na mesma faixa.

**Cenários** (03/12/2026, mesma máquina, 1280 × 720, vsync desligado, carro inteiro, lataria própria,
câmera girando; mediana / percentil 90 em ms):

| Cenário | Carro no elevador | Carro no chão | Chamadas de desenho |
|---|---|---|---|
| oficina | 14,2 / 21,5 | 15,0 / 20,7 | ~340 |
| simples | 11,4 / 13,9 | 11,9 / 15,2 | ~285 |
| estúdio | 9,8 / 12,6 | 10,8 / 14,8 | ~285 |

## Carregamento

O build separa o three.js (dois chunks), o `@react-three` e o catálogo (`codeSplitting` no
`vite.config.ts`); o painel do quiz e o visualizador de figuras só são baixados quando abertos. Em
03/12/2026, na máquina de desenvolvimento (Chrome headless com a GPU real, `vite preview`, cache vazio),
o primeiro quadro saiu em ~2,0 s e o carro completo em ~5,7 s, antes e depois da divisão (~9,7–10 s a
20 Mbps): a diferença fica dentro da variação entre execuções. O ganho é o cache das bibliotecas entre
publicações.

Os glb das peças chegam em duas etapas: o `opala.glb` com a carroceria e, em segundo plano, o
`opala_detalhe.glb`, com o aviso "carregando detalhes". Até ele chegar, as peças dele não aparecem
nem entram no quiz, e um **ver no 3D** nelas espera. Com texturas em WebP e malhas quantizadas, os
dois somam 4,3 MB (3,3 + 1,0); o `opala.glb` único anterior tinha 12,4 MB. KTX2 não é usado.

## Publicação

`.github/workflows/pages.yml`: a cada push em `main`, `npm ci`, `npm test`, `npm run build:publico` e
deploy no GitHub Pages. O build público (`--mode publico` ou `PUBLICO=1`) usa a base `/Opala3D/` e, no
fim, o plugin de `vite.publico.ts` apaga do `dist` as figuras e qualquer modelo que não seja o
`opala.glb`, o `opala_detalhe.glb`, o `lataria.glb` ou o `oficina.glb`; `tests/publico.test.ts` faz esse build e falha se sobrar algum. No CI não
existem os STL, o `carroceria.glb` nem as figuras, e os testes que dependem deles são pulados.

O modelo-fonte e o `carroceria.glb` ficam **fora do git** por causa da licença do modelo.

## Versão completa (privada)

A versão local inteira, com a carroceria escaneada e as figuras do manual, vai também para o projeto
Cloudflare Pages `opala3d-completo` (<https://opala3d-completo.pages.dev>), que só abre depois do login
do **Cloudflare Access**. O deploy é direto da máquina (Direct Upload), sem integração com o GitHub:
o build depende de arquivos que não estão neste repositório.

Para atualizar:

```powershell
powershell -ExecutionPolicy Bypass -File tools\deploy_completo.ps1
```

O script faz o build local, confere que o `dist` tem `carroceria.glb` e `figs/` com base `/`, testa
com `curl` que o domínio de produção e os de preview exigem login (302 para o Access, ou 403), publica
e testa de novo. Sem a proteção ele não publica.

### Preparação (uma vez)

1. `npx wrangler@4 login`.
2. Criar o projeto: `npx wrangler@4 pages project create opala3d-completo --production-branch main --force`
   (sem `--force`, o wrangler 4.170 tenta criar um Worker no lugar de um projeto Pages).
3. Publicar uma página vazia, para o projeto existir no ar antes de receber o conteúdo.
4. No painel da Cloudflare, ligar o Access:
   - Zero Trust > Integrations > Identity providers: adicionar **One-time PIN**;
   - Workers & Pages > `opala3d-completo` > Settings > **Enable access policy**, depois **Manage**;
   - na aplicação criada, apagar o `*` do campo Subdomain e salvar (passa a cobrir a produção);
   - voltar ao projeto e clicar de novo em **Enable access policy** (cobre os previews);
   - nas duas aplicações: política **Allow** só com o e-mail autorizado e, como método de login, só o
     One-time PIN.

## Uso

- O clarão da vela só aparece com o raio-X ou o corte ligados, ou com a carroceria (sistema Estrutura)
  escondida; as peças na frente dele o encobrem.
- Clique numa peça: outline + painel com nome, id, sistema, campos opcionais e a figura do catálogo.
- Painel esquerdo: sistemas visíveis, **cenário**, **carroceria**, **explodir** (0–1), **raio-X** (monobloco e assoalhos), **plano de corte** transversal (x) ou longitudinal (z) (mexer no slider já liga o corte), **seção preenchida**, **elevador**, **ver por baixo**.
- **Elevador** desligado: ele some e o carro desce até as rodas tocarem o chão, com a câmera junto.
  Com o carro no chão, **ver por baixo** avisa e oferece religar.
- No **ver no 3D** de um item, se o plano de corte ativo corta a peça, o plano vai para logo além dela
  e o painel avisa "corte ajustado para mostrar a peça". O clique direto no 3D não mexe no corte.
- A câmera do **ver no 3D** mantém a direção do olhar; se o elevador ficar entre ela e a peça, gira em
  torno da vertical até o primeiro ângulo livre.
- **Foco**: as demais peças e o elevador caem para 8% de opacidade e não recebem clique, durante o
  pulso e depois dele até o primeiro movimento da câmera (ou Esc). **Isolar** (painel da
  peça) mantém o foco até **Mostrar tudo** ou Esc.
- Em raio-X a casca fica transparente e não bloqueia o clique nas peças internas.
- Nas listas de itens, os ligados a uma peça (`itens_ref`) têm o ícone **ver no 3D**: selecionam a peça,
  pulsam as ligadas (`_e` e `_d`) por 2 s, enquadram a câmera e ligam o raio-X se a carroceria as esconder.
  Itens sem peça ficam em cinza. O painel da peça tem os links "No manual: Fig. … item …".

## Cenário

Seletor **Cenário** no painel, guardado no navegador:

- **oficina** (padrão): galpão com piso epóxi e faixas, paredes de bloco, porta de enrolar, treliças e
  telhas translúcidas, elevador de 2 colunas com cabos, correntes, painel e braços telescópicos com as
  sapatas sob as longarinas, coletor de óleo sob o motor e mobiliário encostado nas paredes. A câmera
  fica dentro das paredes, também no **ver no 3D**.
- **simples**: o piso quadriculado e o elevador esquemático. É o que aparece enquanto a oficina carrega,
  ou se ela falhar.
- **estúdio**: fundo neutro em gradiente.

O cenário não recebe clique, não entra nos quizzes e fica fora do corte e do raio-X. Não há sombra
dinâmica: a oclusão ambiente vem calculada do `gerar_oficina.py` e a sombra sob o carro (oficina e
estúdio) é refeita só quando algo muda. O `oficina.glb` (0,33 MB, Draco e WebP até 1024 px, repetidos
em instâncias) e o HDRI (1,7 MB) são baixados depois do carro, só se a oficina for escolhida. Depois de
mudar o script: `blender -b -t 2 -P blender/gerar_oficina.py` e `npm run otimizar-glb -- oficina`.

## Direção e suspensão

**Volante** (−540° a +540°, cerca de 3 voltas de batente a batente): pelo controle ou arrastando o
volante no 3D. Movem-se coluna, braço Pitman (com o setor da caixa), barra central, braço
intermediário, tirantes, braços curvos, pontas de eixo, discos, pinças e rodas, no eixo dos pinos
(pivôs). A roda de dentro chega a 33° e a de fora segue Ackermann (entre-eixos e distância entre os
pinos), cerca de 26°.

**Curso** de cada roda (−40 a +70 mm na frente, −50 a +60 mm atrás; até onde nada se toca) e **Passar numa lombada** (as quatro em sequência). Na frente, as
bandejas giram nos eixos, os pivôs acompanham, a mola comprime, o amortecedor encurta e a barra
estabilizadora torce. Atrás, o eixo rígido sobe, desce e inclina, com os quatro braços de controle, a
barra lateral, molas, amortecedores e o cardã.

Simplificações (as posições do `parts.json` são aproximadas):

- Com as juntas do modelo, o paralelogramo rígido daria a roda de fora esterçando mais que a de dentro
  e travaria perto de 15°. Os ângulos das rodas são os de Ackermann e os tirantes têm comprimento
  constante, presos ao braço curvo; a rótula de dentro **desliza ao longo da barra central** (até
  26 mm no batente, cerca de 30 mm com a suspensão no fim do curso).
- No eixo traseiro, os cinco elos mudam menos de 3 mm de comprimento para o eixo poder inclinar.
- Mola e amortecedor são uma malha cada: encurtam por escala no próprio eixo.
- Com o carro no chão, o curso mexe a roda em relação à carroceria, sem apoiar o carro nela.

Funções puras em `src/chassi.ts` (testes em `tests/chassi.test.ts`); aplicação no 3D em
`src/useChassi.ts`.

## Transmissão por dentro (embreagem, câmbio e diferencial)

Ao selecionar uma peça da embreagem, do câmbio ou do diferencial, o painel mostra **Desmontar** e
**Funcionamento**. As peças internas são paramétricas (`pecas_cad/`, cotas e contagem de dentes em
`data/transmissao.json`) e vêm no `opala_detalhe.glb`; cada uma tem `itens_ref` (figs. 339, 343 a 346).

- **Desmontar / Montar**: o conjunto se abre em vista explodida animada ao longo do eixo de montagem, cada peça
  com o número do item do manual flutuando ao lado; o resto do carro esmaece e a carcaça fica translúcida.
  Embreagem: volante, disco de fricção (25), disco de pressão (28), mola de diafragma (10), tampa, rolamento de
  encosto (34), garfo (32) e o câmbio, que sai para trás levando o eixo piloto. Câmbio: eixo piloto (8), eixo
  principal (19), engrenagens da 1ª, 2ª, 3ª e ré (29, 24, 15, 32), trem do secundário (39), intermediária da
  ré, sincronizadores (13 e 26) com os anéis, hastes e garfos (344:18), setores (14 e 15) e tampa lateral.
  Diferencial: coroa e caixa (29, 14), pinhão (29), satélites (20, 24), planetárias (27), eixo dos satélites
  (25) e rolamentos (6, 12, 16).
- **Funcionamento** (painel baixado só quando aberto): *embreagem*: pedal → cabo → garfo → rolamento empurra os
  dedos da mola de diafragma → o aro recua, o disco de pressão se afasta e o disco de fricção fica livre; com o
  motor girando, o eixo piloto para com o pedal pisado. *Câmbio*: alavanca em H (clique ou arraste); a haste e o
  garfo levam a luva do sincronizador, a engrenagem engatada acende e a saída gira na relação de `parts.json`
  (3,07 / 2,02 / 1,39 / 1,00; ré 3,57); só engata com a embreagem acionada (senão, aviso). *Diferencial*: o
  cardã gira o pinhão e a coroa (41:15 = 2,73); em reta as semiárvores giram iguais; com o esterço do volante
  (Ackermann do lote 12) as planetárias giram diferente e os satélites passam a girar.

Simplificações: dentes retos (cônicos no diferencial), contáveis mas sem hélice; o giro das engrenagens segue
os dentes (as relações saem a menos de 0,005 das de `parts.json`, para os pares nunca escorregarem); a mola de
diafragma achata por escala em x em torno do anel de apoio; o aro do disco de pressão recua mais do que o
real (cerca de 10 mm) para a folga aparecer. `tools/verificar_engrenamento.py` confere no CAD que os pares
engrenam girando. Funções puras em `src/transmissao.ts` (testes em `tests/transmissao.test.ts`); estado e
poses no 3D em `src/useTransmissao.ts`; painel em `src/PainelFuncionamento.tsx`.

## Auxiliares do motor por dentro (carburador, distribuidor, alternador e arranque)

As peças internas são paramétricas (`pecas_cad/_auxiliares.py`, cotas móveis, vista explodida, rótulos e
ligações com os circuitos em `data/auxiliares.json`) e vêm no `opala_detalhe.glb`. **Desmontar** abre cada
conjunto fora do cofre; **Funcionamento** abre o painel *Auxiliares*:

- *Carburador*: acelerador (o 2º estágio só abre depois de 55%), boia e agulha, afogador e o jato da bomba de
  aceleração nas aberturas rápidas.
- *Ignição*: a árvore do distribuidor a meia rotação do motor, rotor na ordem 1-5-3-6-2-4, platinado nos
  ressaltos, contrapesos com a rotação e vácuo com a carga.
- *Partida e carga*: **Dar partida** (solenoide, garfo, Bendix na cremalheira, motor pega, Bendix recua) e o
  alternador girando pela correia.

RPM, avanço total e tensão de carga são **estimativa didática** (curvas supostas). Nenhuma medida interna vem do
manual (`estimado: true`); `itens_ref` só nas figs. 359, 360 e 363. O catálogo GM confirma o carburador de corpo duplo Brosol
(a fig. 329 do manual mostra um DFV de corpo simples). O 89 pode ter ignição eletrônica no lugar do platinado.
Funções puras em `src/auxiliares.ts` (testes em `tests/auxiliares.test.ts`).

## Parte elétrica e modo Circuitos

`tools/lote14.py` guarda as posições das peças elétricas e as calhas do chicote (parede corta-fogo,
para-lamas, assoalho e coluna A) e gera, a partir do `data/circuitos.json`, um fio por trecho no
`data/chicote.json`, com uma cor para cada código do manual. Quem desenha as peças é o
`blender/pecas_eletricas.py`. As peças sem figura numerada saem como estimadas, e as posições e rotas são
estimativas do modelo.

O botão **Circuitos** lista os 11 circuitos: o resto do carro esmaece, a corrente anima pelos fios da fonte
até a massa, o fusível com corrente pisca e os interruptores do painel (chave, luzes, comutador, setas,
freio, buzina etc.) ligam o que for do circuito. Regras puras em `src/circuitos.ts` (testes em
`tests/eletrica.test.ts`). O manual é de uma edição antiga, e o painel avisa disso.

## Monte o sistema

O botão **Monte o sistema** desce o carro, mostra só o sistema escolhido (e algumas peças de
referência) e espalha as peças ao lado dele. Arraste cada uma até o lugar: perto o bastante (150 mm,
a marca fica verde) ela encaixa, desde que as dos passos anteriores já estejam montadas; senão volta,
e a dica diz o que vem antes. Há contador, tempo, botão **Dica** e o melhor tempo por sistema no
`localStorage`. Sistemas, peças de referência e ordem ficam em `data/montagem.json`.

## Quiz

O botão **Quiz** troca o painel da peça pelo do quiz, com dois tipos de pergunta, meio a meio:
**que peça é esta?** (peça em foco e 4 opções, de preferência do mesmo sistema) e **onde fica?** (clique
na peça no 3D; arrastar para girar não conta). O par `_e`/`_d` é uma resposta só. Filtros: sistemas,
internas do motor (as móveis, as mesmas que o corte poupa), estimadas e 10, 20 ou todas. Elevador,
raio-X e corte continuam valendo. O melhor placar de cada combinação de filtros fica no `localStorage`;
a rodada **só dos erros** não conta. Regras em `src/quiz.ts`, rodada em `src/useQuiz.ts`.

## Figuras do manual

```powershell
python tools/extrair_figuras.py   # requer pymupdf, pillow e o PDF em refs/manuais/
```

Gera `public/figs/` (fora do git). O painel da peça mostra a miniatura da `ref_fig`; o clique abre o
visualizador (roda do mouse: zoom; arraste; duplo clique: ajustar; Esc ou ×: fechar) com a lista de
itens e busca por nome. Sem `public/figs/indice.json`, o painel avisa para rodar o script; no site
publicado, avisa que as figuras ficam só na versão local. A lista de itens aparece nos dois casos.

## Catálogo GM de peças (só versão local)

```powershell
python tools/importar_catalogo_gm.py   # requer pymupdf e o PDF em refs/manuais/
python tools/ligar_pn_gm.py            # grava pn_gm em data/parts.json
```

O importador gera `data/catalogo_gm.json` e `data/fixadores_gm.json` (os dois fora do git; cópia em
`Opala3D-assets/data/`; o segundo traz medidas de parafusos, porcas, arruelas
e presilhas, base para a geometria) e as vistas explodidas em `public/figs_gm/`. Nada disso vai para o
build público; o build completo copia os JSON para `dist/dados_gm/` e o app os lê em tempo de execução. `data/configuracao.json` descreve o carro (1989, modelo 69 = sedã
4 portas, L30, MY6, C64, N40, preto, motor posterior ao corte 9JC016) e as seções que ele não tem; chassi e número do
motor ficam em `data/configuracao_privada.json` (fora do git, opcional; lido pelas ferramentas e testes, não pelo app).
Um item *aplica*, fica a *verificar* ou não aplica. Cortes por número de motor da mesma série (9JC) são comparados
pelo número. Cortes de chassi `A/P-nnnnnn` e `A/S-nnnnnn` do ano do carro são comparados com o sequencial do chassi
(só o resultado vai para o catálogo classificado, nunca o número); o de 5 dígitos perdeu um zero na impressão e vale
como *n* e como *n*×10: só decide quando as duas leituras dão a mesma resposta (A/P-11677 aplica com sequencial
maior que 116770 e não aplica abaixo de 11677; entre os dois fica a verificar). Cortes de outra série dentro de 1989,
datas, cores de acabamento (o catálogo não tem legenda dos códigos) e anos invertidos continuam a verificar. O filtro está em
`tools/catalogo_regras.py` e `src/catalogoGm.ts`; o painel da peça mostra o PN e a barra lateral, a cobertura.

## Fixadores (parafusos, porcas, arruelas, prisioneiros e presilhas)

`src/fixadores.ts` é a biblioteca procedural: oito tipos (parafuso sextavado e flangeado, porca, porca autotravante,
arruela lisa e de pressão, prisioneiro e presilha), com as cotas de norma calculadas a partir da rosca (métrico ISO e
polegada UNC/UNF; M8 tem cabeça de 13 mm, 3/8 tem 9/16") e o comprimento do catálogo. A rosca não é modelada, só o
corpo; cor de aço zincado ou fosfatizado. A cena usa um `InstancedMesh` por tipo e medida (`src/CamadaFixadores.tsx`).

Onde há fixador está em `pontos_fixacao` de cada peça de `data/parts.json` (posição em mm relativa a `geo.pos`, normal,
tipo, rosca, comprimento, números GM do item do catálogo e `estimado` quando a medida não saiu da extração; a `_d`
herda os da `_e`, espelhados). O build público não tem a transcrição do catálogo, por isso cada ponto leva a própria
medida. `python tools/lote16b.py` gera os pontos dos conjuntos já detalhados (cabeçote, tampa de válvulas, cárter,
coletores, bomba d'água, volante e platô, extensão do câmbio, rodas, pinça, tambor e espelho, bandejas, amortecedor,
travessa, barra estabilizadora e suporte do motor) a partir do catálogo, com a quantidade de cada item; o que não
fecha (quantidade "AN", conforme necessário) sai no relatório. Itens sem peça 3D onde assentar (coxim, travessa
traseira, bielas, tampas internas) ainda não têm ponto.

Os fixadores acompanham a peça no explodir, na desmontagem e na bancada, e se afastam um pouco além dela; somem com
**Esconder fixadores**; o clique mostra tipo, medida, PN GM e a peça que ele prende. Um fixador conta como coberto quando
o item do catálogo tem ao menos um ponto.

## Dados e convenções

- `data/parts.json` é a fonte da verdade. mm → m na cena; origem no chão, centro do entre-eixos; x frente, y cima, +z direita; `geo.rot` em graus.
- Peças com id terminado em `_e` (e `espelhar !== false`) geram a cópia `_d` (z invertido, nome "… E" → "… D").
- `peca.itens_ref` (lista de `"fig:item"`): itens do catálogo que a peça representa; a `_d` herda os da `_e`.
- `peca.glb` (`arquivo.glb#Node`): carregado de `public/models/`; se faltar o arquivo ou o node, cai no placeholder.
  - com `glb_transform: "node"`: usa posição, rotação e escala do próprio node (é o caso das peças geradas aqui);
  - sem ele: o node é ajustado à bounding box de `geo` (para modelos externos avulsos).

## Lote 21 — elétrica completa e acumulador do A/C

- `python tools/lote21.py ; node tools/lote21_exportar.mjs ; python tools/lote21.py` gera `data/eletrica21.json` (formas procedurais, 66 peças, sem STL nem glb novos),
  `data/eletrica21_cfg.json` (cinemática do limpador, amperagens, cores dos fios) e as peças em `data/parts.json` (sistema `eletrica`). O acumulador (PN 01132040)
  entra em `ar_condicionado` (forma em `data/mecanica20.json`: rode antes `node tools/lote20_exportar.mjs`); `data/linhas.json` ganha a sucção em dois trechos.
- Lógica em `src/eletrica21.ts`: chave (desligada, acessórios, ignição, partida), fusível queimado por ramo (`Estado.queimados`), limpador (quatro barras, estaciona sozinho),
  corrente por circuito e tensão estimada (três decimais, estimativa didática). Modo Circuitos: "Girar a chave até o motor pegar", queimar/trocar fusíveis, tampa da caixa.
- `blender -b -t 2 -P blender/verificar_interferencias.py -- --corpo=paineis` confere também `blender/_check/eletrica21_ext.glb` (limpador nos extremos, tampa aberta, explodida).
- Não se aplicam: antena motorizada (a do catálogo é telescópica) e relé da ventoinha (a ventoinha é presa à correia). O fusível 5 é modelado em 10 A (sem desembaçador).

