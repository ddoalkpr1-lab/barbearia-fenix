#!/usr/bin/env python3
"""Gera as artes 9:16 de reserva, em estilo pôster de cinema e clima de Réveillon.

Uso: gerar_artes.py FOTO [PASTA_DE_SAIDA]

A data gigante passa por trás da pessoa. O recorte (CONTORNO) foi traçado
para a foto do perfil de boné; outra foto precisa de outro contorno.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1920
AQUI = Path(__file__).resolve().parent
OURO = (222, 178, 92)
PRETO = (14, 10, 4)
# Do topo à base da letra: claro, ouro, sombra, reflexo, ouro escuro
METAL = [(0, (255, 240, 196)), (.22, (236, 190, 98)), (.46, (150, 98, 32)),
         (.54, (250, 218, 146)), (.78, (204, 150, 62)), (1, (112, 70, 22))]
BRANCO, CINZA = (255, 255, 255), (230, 230, 230)
ARTES = [
    dict(arquivo="reserva_hoje_30-12.jpg", numero="30/12", confetes=130, acima="HOJE",
         titulo=["ÚLTIMAS VAGAS."], tamanho=156, abaixo=None,
         chamada="GARANTA A SUA NO DIRECT"),
    dict(arquivo="reserva_reveillon_31-12.jpg", numero="31/12", confetes=330, acima=None,
         titulo=["VAI PASSAR A VIRADA", "DO ANO SEM A RÉGUA?"], tamanho=110,
         abaixo="ÚLTIMAS VAGAS", chamada="AGENDE NO DIRECT"),
]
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


def camada_numero(numero, topo=215, altura=760, largura=1000):
    """Número gigante como máscara, esticado até ocupar a caixa."""
    f = fonte("Anton-Regular.ttf", 900)
    x0, y0, x1, y1 = f.getbbox(numero)
    g = Image.new("L", (int(x1 - x0), int(y1 - y0)), 0)
    ImageDraw.Draw(g).text((-x0, -y0), numero, font=f, fill=255)
    m = Image.new("L", (W, H), 0)
    m.paste(g.resize((largura, altura), Image.Resampling.LANCZOS), ((W - largura) // 2, topo))
    return m


def degrade_metal(topo, altura):
    t = np.clip((np.arange(H) - topo) / altura, 0, 1)
    paradas = [q for q, _ in METAL]
    canais = [np.interp(t, paradas, [c[k] for _, c in METAL]) for k in range(3)]
    return np.stack(canais, -1)[:, None, :] / 255


def bokeh(rng, n):
    """Luzes desfocadas de festa, concentradas no alto e nas laterais."""
    camada = Image.new("L", (W, H), 0)
    for _ in range(n):
        x, y = rng.uniform(-40, W + 40), rng.uniform(-40, 1150)
        raio = rng.uniform(14, 62)
        disco = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(disco)
        v = int(rng.uniform(22, 70))
        d.ellipse((x - raio, y - raio, x + raio, y + raio), fill=v, outline=int(v * 1.5), width=3)
        camada = ImageChops.add(camada, disco)
    return np.asarray(camada.filter(ImageFilter.GaussianBlur(3)), float)[..., None] / 255


def confetes(rng, n):
    """Papel picado dourado caindo, em três planos de foco. RGBA."""
    final = Image.new("RGBA", (W, H), (*OURO, 0))
    tons = [(255, 236, 184), (240, 196, 108), (206, 152, 64), (150, 104, 40), (250, 248, 240)]
    for parte, escala, desfoque in ((.55, .6, 0.4), (.35, 1, 0.8), (.10, 2.1, 5)):
        plano = Image.new("RGBA", (W * 2, H * 2), (*OURO, 0))
        d = ImageDraw.Draw(plano)
        for _ in range(int(n * parte)):
            x = rng.uniform(0, W)
            y = 1080 * rng.beta(1.0, 1.5)
            if rng.random() < .18:  # poucos pelas bordas e no rodapé, longe do texto
                y = rng.uniform(1690, H)
            c, l = rng.uniform(9, 20) * escala, rng.uniform(4, 10) * escala
            a, incl = rng.uniform(0, np.pi), rng.uniform(-.6, .6)
            u = np.array([np.cos(a), np.sin(a)]) * c
            v = np.array([-np.sin(a + incl), np.cos(a + incl)]) * l
            o = np.array([x, y]) * 2
            alfa = 255 if y < 1100 else 120
            d.polygon([tuple(o + p) for p in (u + v, u - v, -u - v, v - u)],
                      fill=(*tons[rng.integers(len(tons))], alfa))
        plano = plano.resize((W, H), Image.Resampling.LANCZOS)
        final.alpha_composite(plano.filter(ImageFilter.GaussianBlur(desfoque)))
    a = np.asarray(final, float) / 255
    return a[..., :3], a[..., 3:]


def brilhos(rng, letra, n=7):
    """Reflexos em cruz sobre a borda dos números."""
    borda = np.argwhere((letra[250:620] > .3) & (letra[250:620] < .7)) + (250, 0)
    luz = np.zeros((H, W))
    y, x = np.mgrid[0:H, 0:W]
    escolhidos = []
    for p in rng.permutation(borda):  # espalhados, a pelo menos 130 px um do outro
        if all(np.hypot(*(p - q)) > 130 and abs(p[1] - q[1]) > 40 for q in escolhidos):
            escolhidos.append(p)
        if len(escolhidos) == n:
            break
    for cy, cx in escolhidos:
        t = rng.uniform(14, 34)
        dx, dy = abs(x - cx), abs(y - cy)
        luz += np.exp(-dx / t - dy / 1.4) + np.exp(-dy / t - dx / 1.4)
        luz += .5 * np.exp(-(dx ** 2 + dy ** 2) / (t * .5) ** 2)
    return np.clip(luz, 0, 1)[..., None]


def compor(foto, pessoa, arte):
    rng = np.random.default_rng(12)
    y, x = np.mgrid[0:H, 0:W]
    fumaca = nevoa(rng)
    m = camada_numero(arte["numero"])
    letra = np.asarray(m, float) / 255
    halo = np.asarray(m.filter(ImageFilter.GaussianBlur(70)), float) / 255
    ouro = np.array(OURO, float) / 255

    # Números em ouro com purpurina, bisel claro na borda e base na névoa
    foco = np.exp(-(((x - 560) / 700) ** 2 + ((y - 560) / 620) ** 2))
    some = np.clip((1060 - y) / 330, 0, 1) ** 0.8
    purpurina = 1 + .13 * rng.normal(size=(H, W)) + .9 * (rng.random((H, W)) > .992)
    forca = (0.5 + 0.5 * foco) * (0.78 + 0.3 * fumaca) * some
    metal = degrade_metal(215, 760) * (forca * purpurina)[..., None]
    dentro = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), float) / 255
    bisel = np.clip(letra - dentro, 0, 1) * 1.1 * some
    metal = metal + bisel[..., None] * np.array([1, .93, .74])

    # Fundo: brilho quente, bokeh, números, confete e reflexos
    calor = halo * 0.3 * (0.4 + fumaca) * np.clip((1350 - y) / 600, 0, 1)
    fundo = calor[..., None] * ouro + bokeh(rng, arte["confetes"] // 8) * ouro
    fundo = fundo * (1 - letra[..., None]) + np.clip(metal, 0, 1) * letra[..., None]
    cor, alfa = confetes(rng, arte["confetes"])
    fundo = fundo * (1 - alfa) + cor * alfa
    fundo = np.clip(fundo + brilhos(rng, letra), 0, 1)

    # Base da foto escurecida para o texto
    base = np.clip((y / H - 0.56) / 0.2, 0, 1)
    base = (base * base * (3 - 2 * base))[..., None]
    f = np.asarray(foto, float) / 255 * (1 - 0.86 * base)
    pessoa = pessoa * (1 - base)

    # "Screen" fora da pessoa preserva a luz de contorno; dentro, foto intacta
    img = f * pessoa + (1 - (1 - f) * (1 - fundo)) * (1 - pessoa)
    img += rng.normal(0, 0.014, (H, W))[..., None] * (1 - pessoa)
    return Image.fromarray((np.clip(img, 0, 1) * 255).round().astype("uint8"))


def largura_espacada(texto, f, esp):
    return sum(f.getlength(c) + esp for c in texto) - esp


def texto_espacado(d, y, texto, f, cor, esp):
    x = (W - largura_espacada(texto, f, esp)) / 2
    for c in texto:
        d.text((x, y), c, font=f, fill=cor, anchor="ls")
        x += f.getlength(c) + esp


def linha_com_fios(d, y, texto):
    f = fonte("BarlowCondensed-SemiBold.ttf", 54)
    texto_espacado(d, y, texto, f, CINZA, 9)
    meia = largura_espacada(texto, f, 9) / 2 + 28
    for a, b in ((90, W / 2 - meia), (W / 2 + meia, W - 90)):
        d.rectangle((a, y - 20, b, y - 18), fill=OURO)


def escrever(im, arte):
    d = ImageDraw.Draw(im)
    # Botão da chamada
    f_cta = fonte("BarlowCondensed-SemiBold.ttf", 50)
    larg = largura_espacada(arte["chamada"], f_cta, 7) + 110
    d.rectangle(((W - larg) / 2, 1562, (W + larg) / 2, 1652), fill=OURO)
    texto_espacado(d, 1624, arte["chamada"], f_cta, PRETO, 7)

    y = 1508
    if arte["abaixo"]:
        linha_com_fios(d, y, arte["abaixo"])
        y -= 88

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
        y = int(min(topo - 16, ini - 30))
    im.paste((0, 0, 0), (0, 0), m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .8)))
    im.paste(Image.fromarray(tons.astype("uint8")).convert("RGB"), (0, 0), m)

    if arte["acima"]:
        linha_com_fios(d, y - 20, arte["acima"])


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    saida = Path(sys.argv[2]) if len(sys.argv) == 3 else AQUI / "saida"
    saida.mkdir(parents=True, exist_ok=True)
    foto = abrir_foto(sys.argv[1])
    pessoa = mascara_pessoa(foto)
    for arte in ARTES:
        im = compor(foto, pessoa, arte)
        escrever(im, arte)
        destino = saida / arte["arquivo"]
        im.save(destino, quality=95, subsampling=0)
        print(destino.resolve())


if __name__ == "__main__":
    main()
