#!/usr/bin/env python3
"""Gera as artes 9:16 de reserva: preto, champanhe e muito respiro.

Uso: gerar_artes.py FOTO [PASTA_DE_SAIDA]

A data passa por trás da pessoa. O recorte (CONTORNO) foi traçado para a
foto do perfil de boné; outra foto precisa de outro contorno.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1920
AQUI = Path(__file__).resolve().parent
CHAMPANHE = (226, 196, 140)
BRANCO = (246, 243, 237)
ARTES = [
    dict(arquivo="reserva_hoje_30-12.jpg", data="30/12",
         titulo=["Últimas vagas."], tamanho=108,
         chamada="GARANTA A SUA NO DIRECT"),
    dict(arquivo="reserva_reveillon_31-12.jpg", data="31/12",
         titulo=["Vai passar a virada", "do ano sem a régua?"], tamanho=84,
         chamada="ÚLTIMAS VAGAS. AGENDE NO DIRECT"),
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


def fonte(arquivo, tamanho, eixos):
    """Eixos: [peso, tamanho óptico] na Bodoni; [peso] na Jost."""
    try:
        f = ImageFont.truetype(str(AQUI / "fontes" / arquivo), tamanho)
        f.set_variation_by_axes(eixos)
        return f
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


def compor(foto, pessoa, data):
    """Data em champanhe atrás da pessoa, com luz suave e nada mais."""
    f = fonte("BodoniModa.ttf", 600, [400, 20])
    x0, y0, x1, y1 = map(int, f.getbbox(data))
    g = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(g).text((-x0, -y0), data, font=f, fill=255)
    largura, topo = 940, 270
    g = g.resize((largura, round(g.height * largura / g.width)), Image.Resampling.LANCZOS)
    m = Image.new("L", (W, H), 0)
    m.paste(g, ((W - largura) // 2, topo))
    letra = np.asarray(m, float)[..., None] / 255
    halo = np.asarray(m.filter(ImageFilter.GaussianBlur(60)), float)[..., None] / 255

    y = np.arange(H)[:, None, None]
    tom = np.interp(y, [topo, topo + g.height], [1.0, 0.68])
    fundo = np.clip(letra * tom + halo * 0.10, 0, 1) * np.array(CHAMPANHE) / 255

    base = np.clip((y / H - 0.56) / 0.2, 0, 1)
    base = base * base * (3 - 2 * base)
    fo = np.asarray(foto, float) / 255 * (1 - 0.97 * base)
    # "Screen" fora da pessoa preserva a luz de contorno; dentro, foto intacta
    img = fo * pessoa + (1 - (1 - fo) * (1 - fundo)) * (1 - pessoa)
    return Image.fromarray((np.clip(img, 0, 1) * 255).round().astype("uint8"))


def largura_espacada(texto, f, esp):
    return sum(f.getlength(c) + esp for c in texto) - esp


def texto_espacado(d, y, texto, f, cor, esp):
    x = (W - largura_espacada(texto, f, esp)) / 2
    for c in texto:
        d.text((x, y), c, font=f, fill=cor, anchor="ls")
        x += f.getlength(c) + esp


def escrever(im, arte):
    d = ImageDraw.Draw(im)
    texto_espacado(d, 1610, arte["chamada"], fonte("Jost.ttf", 36, [500]), CHAMPANHE, 7)
    d.rectangle((W / 2 - 45, 1518, W / 2 + 45, 1519), fill=CHAMPANHE)
    f = fonte("BodoniModa.ttf", arte["tamanho"], [500, 11])
    y = 1440
    for linha in reversed(arte["titulo"]):
        d.text((W / 2, y), linha, font=f, fill=BRANCO, anchor="ms")
        y -= round(arte["tamanho"] * 1.2)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    saida = Path(sys.argv[2]) if len(sys.argv) == 3 else AQUI / "saida"
    saida.mkdir(parents=True, exist_ok=True)
    foto = abrir_foto(sys.argv[1])
    pessoa = mascara_pessoa(foto)
    for arte in ARTES:
        im = compor(foto, pessoa, arte["data"])
        escrever(im, arte)
        destino = saida / arte["arquivo"]
        im.save(destino, quality=95, subsampling=0)
        print(destino.resolve())


if __name__ == "__main__":
    main()
