# Relatório da sessão noturna

## Commits (sem push)
- `25e94b5` fix: 4.1/S a esquerda e CHEVROLET a direita; timeout dos testes de malha (bloco 0)
- `dc93ad1` fix: linhas sem cruzamento entre si e com pecas (bloco 1)
- `e370c07` feat: abracadeiras e porcas nas pontas das linhas (bloco 2)
- feat: lubrificacao, juntas e retentores, cabecote completo (bloco 4)
- este relatório

O bloco 3 (portas) **não fechou**: ver abaixo.

## Cobertura
| | antes | depois |
|---|---|---|
| peças | 281/1394 (20,158%) | 289/1394 (20,732%) |
| fixadores | 110/415 (26,506%) | 111/415 (26,747%) |

## Verificador (linha [ok])
- Blocos 0, 1 e 2: 2880 linhas, penetra 0, conflito 0, fora 0, colide 0, acoplada 642, articulada 4, na_chapa 16, so_caixa 1835.
- Bloco 4, 3ª e última rodada: 2922 linhas, penetra 0, **conflito 1**, fora 0, colide 0, acoplada 683, articulada 4, na_chapa 16, so_caixa 1835.
  O conflito era a bomba de óleo contra o cárter na vista explodida. Depois dessa rodada a bomba passou a sair junto com o cárter
  (`hospedeiro`), o que não muda nada em repouso. Conferido só por malha no Blender (bomba x cárter e bomba x travessa na explodida:
  0 triângulos), sem 4ª rodada do verificador. **A linha [ok] com conflito 0 ainda não foi observada**: rodar o verificador confirma.

## O que mudou
- Bloco 0: emblemas na leitura certa; timeout dos testes de malha.
- Bloco 1: rotas das linhas replanejadas por malha e raio (311 cruzamentos linha x peça e 42 entre linhas zerados). Restam 84
  passagens declaradas linha x peça e os feixes do chicote.
- Bloco 2: abraçadeiras e porcas nas pontas das linhas. Números GM ligados: 11088881, 11083901, 11087712 (estimados).
- Bloco 4: 20 peças no sistema motor (`tools/lote23.py`), todas estimadas: bomba de engrenagens, pescador com tela, válvula
  reguladora, base do filtro, vareta e tubo, galerias, juntas (cabeçote, tampa, cárter, coletores), dois retentores, guias, pratos,
  travas, prisioneiros e porcas dos balancins, válvula PCV e mangueira. Pratos e travas seguem a ordem 1-5-3-6-2-4. Pressão do
  óleo estimada pelo RPM no painel do motor (três casas, estimativa didática). Testes em `tests/motor22.test.ts`.

## Decisões (bloco 4)
- Galerias são tubos dentro da peça `galerias_oleo`, não entradas em `linhas.json`, e ficam dentro do bloco (a subida ao cabeçote
  para na face do bloco).
- A bomba não mostra o eixo até o distribuidor (cruzaria o volume do virabrequim).
- Número GM só quando o catálogo dá um: a junta do cabeçote (dois números) e várias outras ficam sem.
- O PCV entrou como ventilação do cárter; a mangueira do filtro de ar à tampa não foi modelada.
- As peças novas não entram no centro do sistema motor, para não deslocar a vista explodida das antigas.
- O verificador ganhou contatos de montagem declarados par a par para essas peças, e não conta como novo o cruzamento na explodida
  que a peça hospedeira já tem.
- O lote 16b não apaga os pontos de fixação da bomba de óleo (vêm do lote 23).

## Bloco 3 (portas): parado, guardado em `git stash`
O auto mode bloqueou ("Destructive or Unwanted Actions") o comando da última tentativa, e ele não foi refeito. O comando:
1. editava `data/paineis.json` (explode Y = 260 nos reforços das portas), `pecas_cad/carroceria/gerar_estrutura.py`
   (reforço traseiro x -1200 -> -1170) e `tests/opcionais22c.test.ts`;
2. regenerava o STL `porta_tras_reforco_e`, rodava `segmentar_lataria.py`, `gerar_tudo.py`, testes, builds e o verificador.

Estado guardado (`git stash list`; `git stash pop` para voltar): trilho curvo de 13 graus (`src/trilho.ts`), dois braços cruzados,
fenda na cintura da chapa, estrutura e armação (aparece por fora), reforço baixado (y 640 -> 385), fechadura dianteira mais para
dentro e mais fina, exceção do vidro baixado removida e regra de canaleta na moldura. Último verificador: penetra 0, conflito 2
(reforço x estrutura dianteira na explodida), colide 2 (sapatas traseiras x reforço traseiro no freio desmontado). Sem capturas.
`pecas_cad/out_carroceria` (ignorado pelo git) ainda tem os STL do bloco 3; para voltar ao estado do HEAD:
`.venv-cad/Scripts/python.exe pecas_cad/carroceria/gerar_estrutura.py porta_diant_reforco_e porta_tras_reforco_e fechadura_porta_diant_e`.

## Pendências
- Rodar o verificador uma vez para confirmar conflito 0 no bloco 4.
- Bloco 3 (acima).
- Posições estimadas nas linhas (molas x flexíveis, caixa de roda x bomba da direção); respiros e cabos sem bocal não têm abraçadeira.
- Sem conferência visual (capturas) nos blocos 2 e 4.
