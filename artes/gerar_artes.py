#!/usr/bin/env python3
"""Gera as artes 9:16 de reserva. Uso: gerar_artes.py FOTO [PASTA_DE_SAIDA]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1920
INICIO_GRADIENTE = 0.62
OPACIDADE_MAX = 0.75
MARGEM_LATERAL = 80
MARGEM_INFERIOR = 270  # livre da barra de resposta dos Stories
BRANCO, CINZA = (255, 255, 255), (230, 230, 230)
FONTES = [
    "DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "LiberationSans-Bold.ttf",
    "arialbd.ttf",
    "Arial Bold.ttf",
]
ARTES = [
    ("reserva_hoje_30-12.jpg", "HOJE, 30/12", "Últimas vagas."),
    ("reserva_reveillon_31-12.jpg", "RÉVEILLON, 31/12", "Chega virando o ano no corte."),
]
CHAMADA = "Agende no direct"


def achar_fonte():
    for nome in FONTES:
        try:
            ImageFont.truetype(nome, 40)
        except OSError:
            continue
        if "DejaVuSans-Bold" not in nome:
            print(f"AVISO: DejaVuSans-Bold não encontrada; usando {nome}")
        return nome
    print("AVISO: nenhuma fonte em negrito encontrada; usando a fonte padrão")
    return None


def fonte(nome, tamanho):
    return ImageFont.truetype(nome, tamanho) if nome else ImageFont.load_default(tamanho)


def quebrar(texto, f):
    """Uma linha se couber; senão, as duas linhas mais equilibradas."""
    limite = W - 2 * MARGEM_LATERAL
    if f.getlength(texto) <= limite:
        return [texto]
    p = texto.split()
    opcoes = [(" ".join(p[:i]), " ".join(p[i:])) for i in range(1, len(p))]
    largura = lambda linhas: max(map(f.getlength, linhas))
    melhor = min(opcoes, key=largura, default=None)
    if melhor is None or largura(melhor) > limite:
        raise ValueError(f"Título não cabe em duas linhas: {texto!r}")
    return list(melhor)


def preparar_fundo(foto):
    with Image.open(foto) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = ImageOps.fit(im, (W, H), Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    y0 = int(H * INICIO_GRADIENTE)
    mascara = Image.new("L", (1, H), 0)
    for y in range(y0, H):
        mascara.putpixel((0, y), round(255 * OPACIDADE_MAX * (y - y0) / (H - 1 - y0)))
    im.paste((0, 0, 0), (0, 0, W, H), mascara.resize((W, H)))
    return im


def criar(fundo, nome_fonte, data, titulo, destino):
    im = fundo.copy()
    d = ImageDraw.Draw(im)
    f_data, f_tit, f_cta = (fonte(nome_fonte, t) for t in (38, 72, 40))
    # Linhas de base, de baixo para cima
    y = H - MARGEM_INFERIOR
    d.text((W / 2, y), CHAMADA, font=f_cta, fill=BRANCO, anchor="ms")
    y -= 100
    linhas = quebrar(titulo, f_tit)
    for linha in reversed(linhas):
        d.text((W / 2, y), linha, font=f_tit, fill=BRANCO, anchor="ms")
        y -= 88
    d.text((W / 2, y - 8), data, font=f_data, fill=CINZA, anchor="ms")
    im.save(destino, quality=95, subsampling=0)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    saida = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(__file__).parent / "saida"
    saida.mkdir(parents=True, exist_ok=True)
    nome_fonte = achar_fonte()
    fundo = preparar_fundo(sys.argv[1])
    for arquivo, data, titulo in ARTES:
        destino = saida / arquivo
        criar(fundo, nome_fonte, data, titulo, destino)
        print(destino.resolve())


if __name__ == "__main__":
    main()
