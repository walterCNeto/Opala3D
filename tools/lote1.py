import json,re,unicodedata
L={
"346":"Flange|Arruela|Porca|Defletor|Elemento de vedação|Rolamento|Espaçador|Calço|Rolamento|Sede do diferencial|Parafuso|Rolamento|Calço|Caixa|Calço|Rolamento|Parafuso|Parafuso Phillips|Arruela|Engrenagem|Engrenagem|Arruela|Arruela|Engrenagem|Eixo|Arruela|Engrenagem|Arruela|Coroa e pinhão|Lubrificante",
"347":"Cupilha|Ponteira|Barra|Parafuso do grampo|Braço|Arruela|Porca|Grampo|Porcas|Cupilha|Cupilha|Porca|Arruela|Braço de ligação|Parafuso do suporte|Eixo Pitman|Arruela de pressão|Porca|Barra central|Porca|Cupilha|Barra de direção|Braço de ligação|Braço de ligação|Cupilha|Porca|Porca do balanço do Pitman",
"348":"Junta|Tampa|Parafuso|Porca|Bujão|Rolamento de roletes|Setor|Rolamento de roletes|Caixa da direção|Rolamento de roletes|Elemento de vedação|Porca|Arruela de pressão|Parafuso|Tampa da caixa de direção|Juntas|Capa|Apoio de esferas|Elemento de vedação|Parafuso de fixação|Apoio de esferas|Capa|Parafuso de fixação|Árvore da direção|Capa|Anel de vedação|Capa|Arruela|Capa da árvore da direção|Luva|Sede do volante da direção|Arruela|Porca|Volante da direção|Mola",
"349":"Braço curvo|Tirante ajustável externo|Braço intermediário e suporte|Tirante central|Braço Pitman|Elemento de fixação da coluna da direção|Capa da coluna|Elemento de fixação|Alavanca de câmbio e botão|Volante da direção|Alavanca de comando das luzes indicadoras de direção (pisca-pisca)|Elemento de fixação|Braçadeira e isolador da coluna",
"350":"Bucha|Arruela|Calço|Parafuso|Arruela de pressão|Eixo|Arruela|Bucha|Braço da suspensão (superior)|Parafuso|Isoladores|Arruela|Travessa dianteira|Porca|Arruela|Bucha|Parafuso|Braço da suspensão (inferior)|Pivô ou junta esférica|Cupilha|Porca|Coxim|Ponta de eixo|Porca|Parafuso|Arruela|Porca|Pivô|Limitador|Coxim|Isoladores|Parafuso|Arruelas|Porca|Arruela|Porca",
"351A":"Braço de controle (superior)|Coxim (borracha)|Coxim (borracha)|Carcaça do eixo traseiro|Amortecedor telescópico|Anel de borracha|Mola helicoidal|Braço de controle (inferior)|Bucha|Árvore da transmissão",
"351B":"Bucha|Parafuso|Parafuso|Porca|Arruela|Porca|Bucha|Porca|Bucha|Porca|Retentor|Porca|Bucha|Luva|Parafuso|Barra|Parafuso|Braço|Parafuso|Bucha|Carcaça|Coxim|Bucha|Arruela|Braço|Porca|Parafuso",
"352":"Coxim|Carcaça|Parafuso|Junta|Elemento de vedação|Tampa da carcaça|Junta|Bujão|Prato|Tambor de freio|Parafuso|Semiárvore|Rolamento de roletes|Trava|Parafuso|Arruela|Porca|Bujão",
"353":"Pino|Alavanca|Prato ou espelho do freio|Pino|Rebite|Mola|Arruela de encosto|Arruela de trava|Alavanca|Mola|Retentor da mola|Mola|Sapata de freio|Mangueira|Pivô ou extensor das sapatas|Cilindro|Válvula|Capa|Anel|Parafuso|Mola|Haste de retenção da sapata|Lona de freio",
"354":"Coifa|Pistão|Gaxeta|Mola",
"355":"Cilindro|Tampa|Diafragma|Mola|Reservatório|Sede|Assento|Mola|Gaxeta|Coifa|Arruela|Suporte|Anel|Junta|Gaxeta|Arruela|Parafuso",
"355B":"Tampa|Reservatório de fluido|Parafuso|Elemento de vedação|Porca|Válvula|Anel retentor|Elemento de vedação|Sede do cilindro-mestre|Elementos do pistão|Elementos do pistão|Elementos do pistão|Elementos do pistão|Elementos do pistão",
"356A":"Tampa do reservatório|Junta da tampa|Filtro de ar|Reservatório de fluido|Luva de retenção da válvula|Válvula|Junta|Sede do cilindro|Gaxeta secundária|Pistão primário|Mola|Pistão secundário|Gaxeta primária|Retentor|Mola secundária|Espaçador|Cabeça da válvula|Assento da válvula",
"357":"Grampo|Pino|Placas de montagem da pastilha|Anel retentor|Anel de vedação|Pinça|Parafuso de sangria|Protetor de poeira (guarda-pó)|Pistão|Gaxeta|Pastilhas",
"358":"Bucha|Espaçador|Porca|Arruela|Arruela|Alavanca|Arruela|Bucha|Parafuso|Mola|Porca|Suporte|Porca|Cabo|Luva|Bucha|Cabo dianteiro|Retentor|Arruela|Arruela|Alavanca|Pino|Rebite|Mola|Garra|Suporte|Suporte|Mola|Mola|Cabo|Cabo traseiro|Suporte|Protetor|Presilha|Trava|Alavanca|Mola|Haste|Freio traseiro",
}
TIT={"346":"Elementos do diferencial","347":"Detalhe do sistema de direção: elementos inferiores","348":"Elementos da coluna e da caixa de direção","349":"Elementos do sistema de direção","350":"Elementos da suspensão dianteira (lado esquerdo)","351A":"Suspensão traseira (vista de conjunto)","351B":"Elementos de controle da suspensão traseira","352":"Carcaça do eixo traseiro, semiárvore, prato e tambor do freio traseiro","353":"Freios traseiros do sistema de freios a disco","354":"Cilindro da roda traseira do freio a tambor","355":"Cilindro ou burrinho mestre duplo (Bendix) — fig. 355-A","355B":"Cilindro duplo do freio (Varca)","356A":"Cilindro mestre do freio a disco","357":"Pinça do freio a disco","358":"Elementos do freio de estacionamento"}
FX=('Parafuso','Porca','Arruela','Cupilha','Chaveta','Rebite','Trava','Pino','Presilha','Grampo','Bujão','Junta','Anel','Bucha','Elemento de vedação','Retentor','Gaxeta','Mola','Calço','Espaçador','Isoladores','Coifa','Capa','Luva')
def slug(s):
  s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower();return re.sub(r'[^a-z0-9]+','_',s).strip('_')
import sys
p=sys.argv[1];c=json.load(open(p,encoding='utf-8'))
n_ok=0
for f in c['figuras']:
  if f['fig'] in L:
    nomes=L[f['fig']].split('|')
    f['titulo']=TIT[f['fig']]
    f['itens']=[{"item":i,"nome":n,"id":f"f{f['fig'].lower()}_{i:02d}_{slug(n)[:30]}","classe":"fixador_vedacao" if n.startswith(FX) else "peca","revisar":False,"origem":"leitura_manual"} for i,n in enumerate(nomes,1)]
    f['itens_faltando']=[];f['revisado']=True;n_ok+=len(nomes)
json.dump(c,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
fal=sum(len(f['itens_faltando']) for f in c['figuras'] if isinstance(f['itens_faltando'],list) and f['itens_faltando']!=['todos'])
rev=sum(i.get('revisar',False) for f in c['figuras'] for i in f['itens'])
print(f"ok: {n_ok} itens em {len(L)} figuras revisadas; faltam {fal}; revisar {rev}")
