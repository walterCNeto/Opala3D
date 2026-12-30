# gerar_tudo: a cadeia dos geradores de dados

`python tools/gerar_tudo.py` roda, na ordem certa, os geradores que escrevem em `data/` (python e node) e repete a volta até
`data/` não mudar mais (no máximo 3 voltas). Não gera STL nem glb.

```
python tools/gerar_tudo.py                 # a cadeia inteira, até convergir
python tools/gerar_tudo.py --ate 20        # do começo até o lote 20
python tools/gerar_tudo.py --so 21         # só o lote 21 (com os passos node dele)
python tools/gerar_tudo.py --verificar     # só confere: roda uma volta numa cópia e não toca em data/
```

Ao final (e no `--verificar`) o script compara o `data/` de antes com o de depois e **falha** se sumiu algum id de peça,
número GM (`pn_gm`/`pn_gm_d`, em peças e linhas), ponto de fixação, linha de `linhas.json` ou ponta de linha (origem e destino,
que são os bocais de mangueira, tubo e fio) sem estar nas remoções esperadas do gerador (`REMOCOES_ESPERADAS` no topo de cada
`lote*.py`, mais o que o gerador manda tirar de propósito). Em execução normal, se a conferência falha, `data/` volta ao que era.

## Regras dos geradores (tools/_dados.py)

- **Aditivo.** Cada gerador troca só o que é dele em `data/parts.json`: o sistema que só ele escreve (`carroceria`, `acabamento`,
  `interior` e os seis do lote 20) ou os ids que ele gera dentro de um sistema compartilhado (`eletrica`, `chicote`,
  `ar_condicionado`). A peça que já existe é trocada no mesmo lugar e na mesma ordem de campos; a nova vai para o fim do
  sistema. Os outros sistemas e ids passam intactos. O que um gerador tira fica registrado (`REMOVIDO sistema/id`) e o
  `gerar_tudo` confere.
- **Estrutural.** Nenhum gerador edita mais o texto do `parts.json` por regex (o texto dependia do recuo do arquivo e, como a
  regex era "até o fim da lista de sistemas", cada lote apagava o próprio sistema **e tudo o que vinha depois**). Lê-se o JSON,
  troca-se o que é do gerador e grava-se no formato que o arquivo já tem (`json.dumps(indent=1)`, sem newline final; o fim de
  linha e o BOM do arquivo ficam como estavam; arquivo sem mudança não é regravado).
- **Idempotente.** Rodar de novo no mesmo estado não muda nenhum byte.

## O que cada gerador lê e escreve

`parts` = `data/parts.json`. Todos os `.py` e `.mjs` abaixo estão em `tools/`.

| Passo | Lê | Escreve |
|---|---|---|
| `ligar_pn_gm.py` | `parts`, `catalogo_gm.json` (filtrado), `catalogo_pecas.json` | `parts`: `pn_gm` das peças (mantém o número que já existe quando não há par seguro); aditivo e idempotente. Roda antes de todos os lotes que leem `pn_gm` |
| `lote14.py` | `circuitos.json`; `parts` (volante, distribuidor, `glb` das peças elétricas) | `chicote.json`; `parts`: sistema `chicote` (12 chicotes, reescritos sem perder campos dos outros lotes) e, em `eletrica`, só as peças que ainda faltam; `ref_fig` do distribuidor na primeira vez |
| `lote16b.py` | `parts`, `catalogo_gm.json`, `fixadores_gm.json`, `configuracao*.json` | `parts`: `pontos_fixacao` das 26 peças dos conjuntos antigos (`estrutura`, `susp_*`, `direcao`, `eixo_traseiro`, `freios`, `motor`, `transmissao`, `escapamento`, `rodas`). Não toca nos pontos das peças dos lotes 17 a 21 |
| `lote17.py` | `paineis.json`, `paineis_medido.json`, `catalogo_gm.json`, `fixadores_gm.json` | `parts`: sistema `carroceria`; `aberturas.json` (pivôs) |
| `lote18_malhas.mjs` | `public/models/lataria.glb`, `lataria_paineis.glb` | `acabamento_malhas.json` |
| `lote18.py` | `acabamento_malhas.json`, `corta_fogo_furos.json`, `paineis.json`, `catalogo_pecas.json`, `catalogo_gm.json`, `fixadores_gm.json`, `acabamento.json` (limites) | `acabamento.json` (formas); `parts`: sistema `acabamento` e `forma`/`hospedeiro` das luminárias que já existem em `eletrica` |
| `lote18_exportar.mjs` | `acabamento.json`, `acabamento_malhas.json`, `src/acabamento_geom.ts` | `acabamento.json` (limites); `blender/_check/acabamento_ext.glb` |
| `lote19_malhas.mjs` | `public/models/lataria_paineis.glb` | `interior_malhas.json` |
| `lote19.py` | `interior_malhas.json`, `interior.json` (limites), `lote18.py` (catálogo e ferramentas de número GM) | `interior.json` (formas); `parts`: sistema `interior` |
| `lote19_exportar.mjs` | `interior.json`, `src/acabamento_geom.ts`, `src/interior_transf.ts` | `interior.json` (limites); `blender/_check/interior_ext.glb` |
| `lote20.py` | `mecanica20.json` (limites), `linhas.json`, `pecas_cad/out/manifesto.json` (caixas dos STL), catálogo | `mecanica20.json` (formas; a forma do `acumulador_ac`, que é do lote 21, fica); `parts`: sistemas `susp_tras_borrachas`, `arrefecimento`, `escapamento_fixacao`, `combustivel`, `ar_condicionado`, `direcao_hidraulica` (menos o `acumulador_ac`), `forma` da `boia_combustivel`, `pn_gm` da `bomba_combustivel`, caixa da `mangueiras`; `linhas.json` (troca os componentes estimados pelas peças reais e liga as linhas aos novos bocais) |
| `lote20_exportar.mjs` | `mecanica20.json`, `src/acabamento_geom.ts`, `src/interior_transf.ts` | `mecanica20.json` (limites); `blender/_check/mecanica20_ext.glb` |
| `lote21.py` | `eletrica21.json` (limites), `mecanica20.json` (limite do acumulador), `circuitos.json`, `chicote.json`, `linhas.json` (troncos), catálogo | `eletrica21.json`, `eletrica21_cfg.json`; `mecanica20.json` (forma do `acumulador_ac`); `parts`: peças dele em `eletrica` (tira `retentor_bateria_1/2`), `acumulador_ac` em `ar_condicionado` (tira `filtro_secador`), texto do condensador; `linhas.json` (acumulador na sucção, tubo de orifício no líquido) |
| `lote21_exportar.mjs` | `eletrica21.json`, `src/eletrica21.ts` (via vite), `src/acabamento_geom.ts` | `eletrica21.json` (limites das formas dele; o do `acumulador_ac` fica); `blender/_check/eletrica21_ext.glb` |
| `lote16c_malhas.mjs` | `parts`, `public/models/*.glb` | `linhas_malhas.json` |
| `lote16c.py` | `freios.json`, `chicote.json`, `parts`, `catalogo_gm.json`, `linhas_ajustes.json` | `linhas.json` inteiro (é o dono do arquivo; o `lote20` e o `lote21` reaplicam os ajustes deles por cima) |
| `lote22b.py` | `parts`, `auxiliares.json`, `chicote.json` | `parts`: y das 9 peças do alternador; `auxiliares.json`; pontos de fio do alternador em `chicote.json` |
| `gerar_bocais.py` | `pecas_cad/*.py` (a lista `BOCAIS` de cada peça CAD), `pecas_cad/out/manifesto.json`, `mecanica20.json` (primitivas das peças que não são CAD), `parts`, `linhas.json` | `parts`: `bocais` (id, `pos` mm no referencial do STL, `dir` unitária, `d`, `tipo`) logo depois de `geo` e a caixa `geo.envelope` das peças CAD que ganharam espigas; `linhas.json`: `bocais` dos componentes de linha, `origem`/`destino` como `{peca, bocal}`, `terminais` (abraçadeira ou porca de cada ponta, desenhadas por `src/terminais.ts`), pontos (guia reta de `guia_mm` na direção do bocal em cada ponta, miolo em `miolo`) e `isenta`. **Fica quase no fim da cadeia**: `lote16c` refaz `linhas.json` do zero e `lote20`/`lote21` o ajustam, e o `gerar_bocais` religa tudo aos bocais por último |
| `planejar_linhas.mjs` | `parts`, as malhas das peças (GLB e formas), `linhas.json`, `tools/planejar_linhas_dados.json` (passagens, desvios e feixes declarados à mão), `linhas_rotas.json` (cache) | `linhas.json`: desvia as linhas que encostam em peça ou em outra linha (folga por raio e malha, `tools/folga_linhas.ts`), grava `passagens` e `feixes`, apaga `isenta`/`pontas_em`; nos chicotes guarda o traçado de origem em `pontos_base`, de onde o `lote21` tira conectores e passa-fios. `linhas_rotas.json`: rota achada por linha, reaproveitada enquanto a entrada não muda (`--do-zero` ignora). **Último passo** |

### Dependências entre eles (o que obriga a ordem)

- `lote16b` depende só de `parts` já ter as peças dos conjuntos antigos e, como agora só toca nas 26 peças dele, já não precisa
  vir antes do `lote18`; fica no começo da cadeia, antes do `lote22b` (os pontos são relativos a `geo.pos`, então acompanham o
  alternador quando ele desce).
- `lote14` gera o `chicote.json` com o alternador na cota antiga; o `lote22b` (que roda depois) desce os fios dele. Os dois
  continuam na ordem 14 → 22b.
- `lote18`, `19`, `20` e `21` seguem o ciclo **python → node → python**: o python grava as formas e o `geo` com os limites que já
  há, o node mede os limites das formas, o python grava o `geo` com eles. `acabamento.json`, `interior.json` e `eletrica21.json`
  ficam no formato do python (`0.0`) e `mecanica20.json` no do node (`0`), que é o que o repositório tem; por isso o
  `lote20_exportar` fecha os lotes 20, 21, 16c e 22b.
- `lote21` precisa dos troncos do chicote em `linhas.json` (do `lote16c`) e o `lote16c` precisa do `acumulador_ac` (do `lote21`).
  Esse ciclo se fecha na volta seguinte; é o motivo de repetir até convergir (a partir de um `data/` sem limites medidos, 2 voltas).
- `lote20` e `lote21` guardam um do outro o que é do outro: o `acumulador_ac` (peça em `ar_condicionado` e forma/limite em
  `mecanica20.json`/`eletrica21.json`) e as notas de `gerado_por` em `linhas.json`.
- `lote16c` refaz o `linhas.json` do zero; depois dele, `lote20` e `lote21` reaplicam os ajustes (todos idempotentes).
- `ligar_pn_gm` vem primeiro: os lotes 18 a 21 leem o `pn_gm` das peças. `gerar_bocais` vem por último, depois de `lote22b`.
- Os bocais de peça CAD ficam no `BOCAIS` do script de `pecas_cad/` (a espiga é desenhada no mesmo arquivo); depois de mudar um deles,
  rode `pecas_cad/gerar_todas.py` (STL e manifesto) e então o `gerar_tudo`. `tools/conferir_bocais_malha.py` confere que a boca está na malha.

## O que cada um apagava antes

| Gerador | Apagava |
|---|---|
| `lote14` | na primeira volta, os sistemas `eletrica` e `chicote` inteiros (as peças do lote 21 e os pontos de fixação do 16b iam junto); depois, ficava sem atualizar `eletrica` |
| `lote16b` | o `pontos_fixacao` de **todas** as peças do arquivo (inclusive os que os lotes 17 a 21 geram junto da peça): por isso tinha de rodar antes do 18 |
| `lote17` | o sistema `carroceria` e todos os sistemas depois dele (regex até o fim da lista) |
| `lote18` | o sistema `acabamento` e todos os depois: `interior`, `susp_tras_borrachas`, `arrefecimento`, `escapamento_fixacao`, `combustivel`, `ar_condicionado`, `direcao_hidraulica` |
| `lote19` | `interior` e todos os depois |
| `lote20` | cada um dos seus seis sistemas e o que vinha depois de cada um (inclusive o `acumulador_ac` do lote 21); também a forma e o limite do `acumulador_ac` em `mecanica20.json` e, sem `--linhas`, os ajustes em `linhas.json` |
| `lote21` | a regex dos sistemas `eletrica_*` antigos (que já não existem) levaria o que viesse depois; `lote21_exportar.mjs` perdia o limite do `acumulador_ac` |
| `lote16c` | os ajustes do `lote20` e do `lote21` em `linhas.json` (refaz o arquivo) |
| `lote22b` | nada |

Além disso, todas as regex dependiam do recuo do `parts.json` (4/6 espaços). O commit 3fcb7e6 deixou o arquivo com recuo de 1
espaço e a cadeia antiga já nem rodava (o `lote14` parava em `ValueError`).

## Fora da cadeia

Não rodam no `gerar_tudo` porque dependem de STL/glb/Blender, são de uma vez só ou não reproduzem mais o `data/` do repositório:

- `pecas_cad/gerar_todas.py` (STL), `blender/*.py` (glb) e `npm run otimizar-glb`: rodam **depois** do `gerar_tudo`.
- `tools/legado/lote4.py`, `lote5.py`, `lote6.py`, `lote7.py`, `lote15.py`, `lote15b.py`, `lote15c.py`: criam as peças paramétricas em
  `parts` a partir de `pecas_cad/out/manifesto.json`. Editam o texto do `parts.json` e já não reproduzem o estado do repositório
  (várias peças foram mexidas depois). Recusam rodar sem `--forcar-legado`; só rodar com revisão do `git diff`.
- `classificar_itens.py`, `importar_catalogo_gm.py`, `lote1.py`, `lote2.py`, `eletrica.py`: catálogo e transcrição.
- `lote18_furos.mjs` (precisa de `blender/_check/poses_chassi.json`, de `poses_chassi.mjs`), `lote16c_ajustar.mjs` (afasta os
  troncos do chicote dos obstáculos; é ajuste manual que grava `linhas_ajustes.json`) e `lote17_flex.mjs` (só imprime): os
  resultados já estão em `data/` e entram como entrada dos lotes 18 e 16c.
- `capturar*.mjs`: capturas de tela.
