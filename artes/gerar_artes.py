#!/usr/bin/env python3
"""Gera as artes 9:16 de reserva, em estilo pôster de cinema.

Uso: gerar_artes.py FOTO [PASTA_DE_SAIDA]
Os recortes dos cortes vêm de recortar_cortes.py e ficam em
artes/fotos/recortes/ (fora do repositório).

A data gigante passa por trás da pessoa. O recorte (CONTORNO) foi traçado
para a foto do perfil de boné; outra foto precisa de outro contorno.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1920
AQUI = Path(__file__).resolve().parent
VERMELHO = (200, 20, 28)  # cor da marca, a mesma do cartão fidelidade
BRANCO = (255, 255, 255)
# Em "cortes": recorte, x e y do topo da cabeça e largura dela na arte
ARTES = [
    dict(arquivo="reserva_hoje_30-12.jpg", numero="30/12",
         titulo=["POUCAS VAGAS DE CORTE HOJE."], tamanho=79,
         chamada="GARANTA JÁ A SUA NO DIRECT",
         cortes=[("IMG_8038.png", -24, 752, 296), ("IMG_7468.png", 778, 740, 312)]),
    dict(arquivo="reserva_reveillon_31-12.jpg", numero="31/12",
         titulo=["VAI PASSAR A VIRADA", "DO ANO SEM A RÉGUA?"], tamanho=74,
         chamada="ÚLTIMAS VAGAS. AGENDE NO DIRECT",
         cortes=[("IMG_6456.png", -34, 750, 306), ("IMG_8059.png", 768, 752, 304)]),
]
# Caixa da cabeça em cada recorte, em fração da largura: x0, y0, x1, y1
CABECA = {
    "IMG_8038.png": (66 / 500, 50 / 500, 385 / 500, 425 / 500),
    "IMG_8059.png": (53 / 500, 38 / 500, 285 / 500, 325 / 500),
    "IMG_7468.png": (70 / 500, 42 / 500, 312 / 500, 368 / 500),
    "IMG_6456.png": (90 / 500, 50 / 500, 455 / 500, 440 / 500),
}
# Contorno iluminado, do braço esquerdo ao direito, na foto já em 1080x1920
CONTORNO = [
    (243, 1071), (255, 1000), (269, 927), (279, 885), (291, 847), (312, 818),
    (365, 779), (380, 745), (411, 719), (396, 688), (401, 656), (420, 648),
    (417, 615), (420, 583), (432, 557), (458, 529), (490, 516), (542, 515),
    (573, 526), (599, 549), (627, 586), (693, 596), (682, 617), (656, 633),
    (631, 638), (651, 667), (638, 682), (646, 693), (646, 724), (637, 767),
    (677, 786), (726, 828), (766, 894), (801, 934), (798, 960), (786, 988),
]
# Fechamento por baixo, onde o corpo some no preto
BASE = [(766, 1052), (729, 1146), (729, H), (260, H), (234, 1260)]


def fonte(arquivo, tamanho):
    try:
        return ImageFont.truetype(str(AQUI / "fontes" / arquivo), tamanho)
    except OSError:
        print(f"AVISO: {arquivo} não encontrada; usando a fonte padrão")
        return ImageFont.load_default(tamanho)


def abrir_foto(caminho):
    with Image.open(caminho) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        return ImageOps.fit(im, (W, H), Image.Resampling.LANCZOS)


def mascara_pessoa(foto):
    """Ajusta o contorno ao pixel mais claro da borda e devolve a máscara."""
    luz = np.asarray(foto.convert("L").filter(ImageFilter.GaussianBlur(1)), float)
    pontos = []
    for a, b in zip(CONTORNO, CONTORNO[1:]):
        a, b = np.array(a, float), np.array(b, float)
        comp = np.hypot(*(b - a))
        normal = np.array([-(b - a)[1], (b - a)[0]]) / comp
        for t in np.arange(0, 1, 4 / comp):
            p = a + t * (b - a)
            desvios = np.arange(-9, 10)
            q = p + desvios[:, None] * normal
            v = luz[q[:, 1].astype(int), q[:, 0].astype(int)] - abs(desvios) * 1.5
            pontos.append(p + normal * desvios[v.argmax()] if v.max() > 45 else p)
    pts = np.array(pontos)
    suave = np.array([np.median(pts[max(0, i - 2):i + 3], axis=0) for i in range(len(pts))])
    m = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(m).polygon([(x * 2, y * 2) for x, y in [*map(tuple, suave), *BASE]], fill=255)
    m = m.resize((W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    return np.asarray(m, float)[..., None] / 255


def nevoa(rng):
    """Ruído em várias escalas, de 0 a 1."""
    total = np.zeros((H, W))
    for n, peso in ((3, 1), (6, .6), (12, .35), (24, .2), (48, .1)):
        r = Image.fromarray((rng.random((n * 2, n)) * 255).astype("uint8"))
        total += peso * np.asarray(r.resize((W, H), Image.Resampling.BICUBIC), float)
    total -= total.min()
    return total / total.max()


def camada_numero(numero, topo=390, altura=600, largura=1000):
    """Número gigante como máscara, esticado até ocupar a caixa."""
    f = fonte("Anton-Regular.ttf", 900)
    x0, y0, x1, y1 = f.getbbox(numero)
    g = Image.new("L", (int(x1 - x0), int(y1 - y0)), 0)
    ImageDraw.Draw(g).text((-x0, -y0), numero, font=f, fill=255)
    m = Image.new("L", (W, H), 0)
    m.paste(g.resize((largura, altura), Image.Resampling.LANCZOS), ((W - largura) // 2, topo))
    return m


def camada_cortes(cortes, desfoque=1.5, brilho=0.95):
    """Clientes atrás da pessoa: preto e branco, desfocados, sumindo embaixo.

    Só recebem luz, desfoque e enquadramento; rosto e corte não mudam.
    """
    cor, alfa = np.zeros((H, W, 3)), np.zeros((H, W, 1))
    for nome, x, y, largura in cortes:
        x0, y0, x1, y1 = CABECA[nome]
        with Image.open(AQUI / "fotos" / "recortes" / nome) as r:
            r = r.convert("RGBA")
        esc = largura / ((x1 - x0) * r.width)
        ox, oy = x - x0 * r.width * esc, y - y0 * r.width * esc
        r = r.resize((round(r.width * esc), round(r.height * esc)), Image.Resampling.LANCZOS)
        cinza, a = Image.new("L", (W, H)), Image.new("L", (W, H))
        cinza.paste(r.convert("RGB").convert("L"), (round(ox), round(oy)))
        a.paste(r.getchannel("A"), (round(ox), round(oy)))
        g = np.asarray(cinza.filter(ImageFilter.GaussianBlur(desfoque)), float) / 255
        m = np.asarray(a.filter(ImageFilter.GaussianBlur(desfoque)), float) / 255
        # Luz vermelha da data batendo na borda
        borda = m * (1 - np.asarray(a.filter(ImageFilter.GaussianBlur(11)), float) / 255)
        tom = (g ** 1.45 * brilho)[..., None] + borda[..., None] * np.array(VERMELHO) / 255 * 1.3
        fim = y + (y1 - y0) / (x1 - x0) * largura
        luz = np.clip((fim + 60 - np.arange(H)) / 190, 0, 1)[:, None, None]
        m = m[..., None]
        cor = cor * (1 - m) + tom * luz * m
        alfa = alfa * (1 - m) + m
    return np.clip(cor, 0, 1), alfa


def compor(foto, pessoa, numero, cortes):
    rng = np.random.default_rng(12)
    y, x = np.mgrid[0:H, 0:W]
    fumaca = nevoa(rng)
    m = camada_numero(numero)
    letra = np.asarray(m, float) / 255
    halo = np.asarray(m.filter(ImageFilter.GaussianBlur(70)), float) / 255

    # Luz do número: mais forte atrás da cabeça, sumindo na névoa embaixo
    foco = np.exp(-(((x - 560) / 620) ** 2 + ((y - 600) / 560) ** 2))
    some = np.clip((1090 - y) / 420, 0, 1) ** 0.8
    forca = letra * (0.42 + 0.68 * foco) * (0.72 + 0.4 * fumaca) * some
    brilho = halo * 0.26 * (0.4 + fumaca) * np.clip((1350 - y) / 600, 0, 1)
    cor = np.array(VERMELHO, float) / 255
    fundo = np.clip((forca + brilho)[..., None] * cor * 1.08, 0, 1)

    # Os cortes entram entre a data e a pessoa
    clientes, a = camada_cortes(cortes)
    fundo = fundo * (1 - a) + clientes * a

    # "Screen" fora da pessoa preserva a luz de contorno; dentro, foto intacta
    f = np.asarray(foto, float) / 255
    img = f * pessoa + (1 - (1 - f) * (1 - fundo)) * (1 - pessoa)

    # Base escura para o texto; grão fora da pessoa e na base já apagada
    base = np.clip((y / H - 0.56) / 0.2, 0, 1)
    img *= (1 - 0.86 * base * base * (3 - 2 * base))[..., None]
    grao = rng.normal(0, 0.014, (H, W))[..., None] * np.maximum(1 - pessoa, base[..., None])
    img = np.clip(img + grao, 0, 1)
    return Image.fromarray((img * 255).round().astype("uint8"))


def colocar_logo(im, topo=140, altura=220):
    """Logo no alto; o fundo preto dela some na mistura "screen"."""
    with Image.open(AQUI.parent / "logo.jpg") as logo:
        logo = logo.convert("RGB")
    logo = logo.resize((round(logo.width * altura / logo.height), altura), Image.Resampling.LANCZOS)
    x = (W - logo.width) // 2
    area = (x, topo, x + logo.width, topo + altura)
    im.paste(ImageChops.screen(im.crop(area), logo), area)


def largura_espacada(texto, f, esp):
    return sum(f.getlength(c) + esp for c in texto) - esp


def texto_espacado(d, y, texto, f, cor, esp):
    x = (W - largura_espacada(texto, f, esp)) / 2
    for c in texto:
        d.text((x, y), c, font=f, fill=cor, anchor="ls")
        x += f.getlength(c) + esp


def escrever(im, arte):
    d = ImageDraw.Draw(im)
    # Botão da chamada
    f_cta = fonte("BarlowCondensed-SemiBold.ttf", 42)
    larg = largura_espacada(arte["chamada"], f_cta, 5) + 90
    d.rectangle(((W - larg) / 2, 1578, (W + larg) / 2, 1652), fill=VERMELHO)
    texto_espacado(d, 1629, arte["chamada"], f_cta, BRANCO, 5)

    y = 1534

    # Título, com degradê metálico discreto e sombra
    f_tit = fonte("Anton-Regular.ttf", arte["tamanho"])
    caixa_alta = -f_tit.getbbox("H", anchor="ls")[1]
    m = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(m)
    tons = np.full((H, W), 255.0)
    for linha in reversed(arte["titulo"]):
        dm.text((W / 2, y), linha, font=f_tit, fill=255, anchor="ms")
        ini = y - caixa_alta
        tons[int(ini):y + 1] = np.linspace(255, 196, y + 1 - int(ini))[:, None]
        # Próxima linha acima, com folga para o acento
        topo = y + f_tit.getbbox(linha, anchor="ls")[1]
        y = int(min(topo - 10, ini - 20))
    im.paste((0, 0, 0), (0, 0), m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .8)))
    im.paste(Image.fromarray(tons.astype("uint8")).convert("RGB"), (0, 0), m)



def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    saida = Path(sys.argv[2]) if len(sys.argv) == 3 else AQUI / "saida"
    saida.mkdir(parents=True, exist_ok=True)
    foto = abrir_foto(sys.argv[1])
    pessoa = mascara_pessoa(foto)
    for arte in ARTES:
        im = compor(foto, pessoa, arte["numero"], arte["cortes"])
        colocar_logo(im)
        escrever(im, arte)
        destino = saida / arte["arquivo"]
        im.save(destino, quality=95, subsampling=0)
        print(destino.resolve())


if __name__ == "__main__":
    main()
