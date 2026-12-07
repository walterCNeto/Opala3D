"""Lote 17: estrutura simples da carroceria em painéis (build123d). Só o lado esquerdo (z < 0) e as peças centrais;
o lado direito sai do espelho, feito no blender/segmentar_lataria.py.

Uso:  python pecas_cad/carroceria/gerar_estrutura.py [id ...]      (sem ids: todas; python do .venv-cad)

Referencial: o do carro, em mm (x frente, y cima, +z direita), SEM recentrar: o segmentar_lataria.py lê os STL como
estão e mede a caixa de cada peça. Os STL ficam em pecas_cad/out_carroceria/ (fora do git; o glb publicado é o
lataria_paineis.glb). Todas as formas são estimadas: o manual não traz figura com cotas dessas chapas; as posições
vêm das aberturas e das chapas já modeladas (assoalho, longarinas) e das caixas das portas na lataria.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
sys.dont_write_bytecode = True
import _comum  # noqa: E402
from _comum import caixa, cil, exportar_stl  # noqa: E402

_comum.SAIDA = AQUI.parent / "out_carroceria"

E_CHAPA = 1.5  # mm, chapa estampada


def canal_z(x, y_topo, z0, z1, largura, altura, flange=18.0):
    """Travessa em U com a boca para cima, de z0 a z1, com abas de solda no topo."""
    meia = largura / 2
    peca = caixa((x - meia, x + meia), (y_topo - altura, y_topo), (z0, z1))
    peca += caixa((x - meia - flange, x + meia + flange), (y_topo - E_CHAPA, y_topo), (z0, z1))
    peca -= caixa((x - meia + E_CHAPA, x + meia - E_CHAPA), (y_topo - altura + E_CHAPA, y_topo + 1), (z0 - 1, z1 + 1))
    return peca


def canal_x(z, y_topo, x0, x1, largura, altura, flange=14.0):
    """Armação em U, de x0 a x1, com a boca para cima."""
    meia = largura / 2
    peca = caixa((x0, x1), (y_topo - altura, y_topo), (z - meia, z + meia))
    peca += caixa((x0, x1), (y_topo - E_CHAPA, y_topo), (z - meia - flange, z + meia + flange))
    peca -= caixa((x0 - 1, x1 + 1), (y_topo - altura + E_CHAPA, y_topo + 1), (z - meia + E_CHAPA, z + meia - E_CHAPA))
    return peca


PISO_BAIXO = 296.0  # 1 mm abaixo da face de baixo do assoalho (297, em pecas_cad/_estrutura.py): não se cruzam
PISO_CIMA = 301.0  # 1 mm acima do assoalho de 3 mm: o que assenta por cima
LONG_Z = 256.0  # |z| da face de dentro das longarinas (que ocupam 258..544): as travessas ficam entre elas

# ---------------------------------------------------------------- assoalho
def travessa_assoalho(x, largura=70.0, altura=34.0, z0=-LONG_Z, z1=LONG_Z, rebaixo_cambio=False):
    def f():
        peca = canal_z(x, PISO_BAIXO, z0, z1, largura, altura)
        if rebaixo_cambio:
            # o fundo do câmbio passa por cima da travessa: o recorte tira o topo da alma, e o fundo do U segue inteiro
            peca -= caixa((x - largura, x + largura), (283.0, PISO_BAIXO + 2), (-130.0, 130.0))
        return peca

    return f


def travessa_transmissao():
    # a que segura o coxim traseiro do câmbio: mais alta; só do lado direito, porque a esquerda é do escapamento
    return canal_z(-330.0, PISO_BAIXO, 130.0, LONG_Z, 90.0, 48.0)


def reforco_quadro_e():
    return canal_x(-290.0, 403.0, 1000.0, 1400.0, 48.0, 35.0, flange=6.0)  # por cima da longarina (258..322)


def suporte_traseiro_e():
    # assenta por cima do assoalho, na cabine, para ligar o banco traseiro ao reforço; nada passa por cima dele
    x0, x1, z0, z1 = -860.0, -800.0, -500.0, -440.0
    peca = caixa((x0, x1), (PISO_CIMA, PISO_CIMA + 38.0), (z0, z1))
    peca -= caixa((x0 + E_CHAPA, x1 - E_CHAPA), (PISO_CIMA + E_CHAPA, PISO_CIMA + 39.0), (z0 + E_CHAPA, z1 - E_CHAPA))
    peca += caixa((x0 - 20.0, x1 + 20.0), (PISO_CIMA, PISO_CIMA + 2.0), (z0 - 20.0, z1 + 20.0))
    return peca


def armacao_interna_diant_e():
    return canal_x(-562.0, PISO_CIMA + 44.0, 100.0, 640.0, 36.0, 44.0)


def armacao_interna_central_e():
    return canal_x(-562.0, PISO_CIMA + 44.0, -700.0, 100.0, 36.0, 44.0)


def extensao_armacao_diant_e():
    return canal_x(-562.0, PISO_CIMA + 50.0, 640.0, 745.0, 36.0, 50.0)


def painel_corta_fogo():
    """Curvão (painel corta-fogo): chapa entre o cofre do motor e a cabine, com o recorte do túnel do câmbio."""
    peca = caixa((640.0, 640.0 + E_CHAPA * 2), (320.0, 945.0), (-655.0, 655.0))
    peca -= caixa((639.0, 644.0), (319.0, 640.0), (-170.0, 170.0))
    # nervura horizontal
    peca += caixa((640.0 - 10.0, 640.0), (700.0, 720.0), (-640.0, 640.0))
    return peca


# ---------------------------------------------------------------- portas
def reforco_porta(x0, x1, y=640.0, z=-835.0):
    """Barra anti-intrusão: tubo com as duas chapas de ponta."""
    peca = cil(14.0, (x0, y, z), (x1, y, z)) - cil(11.5, (x0, y, z), (x1, y, z))
    for x in (x0, x1):
        peca += caixa((x - 3, x + 3), (y - 40, y + 40), (z - 25, z + 25))
    return peca


def dobradica(x, y, z=-878.0):
    """Dobradiça: pino vertical, aba na porta (para dentro, em z+) e aba na coluna."""
    peca = cil(6.5, (x, y - 40, z), (x, y + 40, z))
    peca += caixa((x - 4.0, x + 4.0), (y - 38, y + 38), (z - 2, z + 38))  # aba da coluna
    peca += caixa((x - 40.0, x - 4.0), (y - 38, y + 38), (z - 2 + 28, z + 38))  # aba da porta
    peca -= cil(3.0, (x, y - 41, z), (x, y + 41, z))
    return peca


def dobradica_capo(x=810.0, y=950.0, z=-540.0):
    peca = cil(7.0, (x, y, z - 35), (x, y, z + 35))
    peca += caixa((x - 4, x + 4), (y - 55, y + 5), (z - 35, z + 35))  # aba no pára-lama/curvão
    peca += caixa((x - 4, x + 90), (y - 4, y + 4), (z - 35, z + 35))  # braço no capô
    peca -= cil(3.5, (x, y, z - 36), (x, y, z + 36))
    return peca


def dobradica_tampa(x=-1860.0, y=940.0, z=-500.0):
    peca = cil(7.0, (x, y, z - 35), (x, y, z + 35))
    peca += caixa((x - 4, x + 4), (y - 55, y + 5), (z - 35, z + 35))
    peca += caixa((x - 90, x + 4), (y - 4, y + 4), (z - 35, z + 35))
    peca -= cil(3.5, (x, y, z - 36), (x, y, z + 36))
    return peca


def fechadura(x, y=850.0, z=-815.0):
    """Fechadura: caixa do trinco com a língua para a coluna."""
    peca = caixa((x - 35, x + 35), (y - 55, y + 55), (z - 22, z + 22))
    peca -= caixa((x - 35 + E_CHAPA, x + 35 - E_CHAPA), (y - 55 + E_CHAPA, y + 55 - E_CHAPA), (z - 22 + E_CHAPA, z + 22 - E_CHAPA))
    peca += cil(8.0, (x - 30, y, z), (x - 56, y, z))
    return peca


PECAS = {
    # o câmbio (z ±120) e o tubo de escape (z -320..90) passam por baixo do assoalho aqui: só o trecho do lado direito
    "travessa_assoalho_diant": travessa_assoalho(540.0, z0=130.0),
    "travessa_assoalho_central": travessa_assoalho(280.0),
    "travessa_assoalho_intermediaria": travessa_assoalho(20.0),
    "travessa_caixa_transmissao": travessa_transmissao,
    # o cardã (z 0) e o escapamento (z < 0) passam por baixo: só o trecho do lado direito
    "travessa_assoalho_tras": travessa_assoalho(-840.0, z0=130.0),
    "reforco_quadro_diant_e": reforco_quadro_e,
    "suporte_tras_assoalho_e": suporte_traseiro_e,
    "armacao_interna_assoalho_diant_e": armacao_interna_diant_e,
    "armacao_interna_assoalho_central_e": armacao_interna_central_e,
    "extensao_armacao_assoalho_diant_e": extensao_armacao_diant_e,
    "painel_corta_fogo": painel_corta_fogo,
    "porta_diant_reforco_e": lambda: reforco_porta(560.0, -300.0),
    "porta_tras_reforco_e": lambda: reforco_porta(-440.0, -1200.0),
    "dobradica_porta_diant_sup_e": lambda: dobradica(668.0, 900.0),
    "dobradica_porta_diant_inf_e": lambda: dobradica(668.0, 380.0),
    "dobradica_porta_tras_sup_e": lambda: dobradica(-365.0, 900.0),
    "dobradica_porta_tras_inf_e": lambda: dobradica(-365.0, 380.0),
    "fechadura_porta_diant_e": lambda: fechadura(-300.0),
    "fechadura_porta_tras_e": lambda: fechadura(-1215.0),
    "dobradica_capo_e": dobradica_capo,
    "dobradica_tampa_e": dobradica_tampa,
}

if __name__ == "__main__":
    ids = sys.argv[1:] or list(PECAS)
    for pid in ids:
        r = exportar_stl(PECAS[pid](), pid)
        print(f"[ok] {pid}: {r['triangulos']} triângulos, bbox {r['dim']} mm")
