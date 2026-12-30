#!/usr/bin/env python3
"""Remove o fundo das fotos dos cortes. Uso: recortar_cortes.py MODELO.onnx [FOTO.jpeg ...]

Lê artes/fotos/*.jpeg e grava artes/fotos/recortes/*.png (fora do repositório).
Modelo: BiRefNet-portrait, publicado nas releases do projeto rembg.
Ele usa muita memória; se faltar, rode uma foto por vez.
"""
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
from pymatting import estimate_foreground_ml

FOTOS = Path(__file__).resolve().parent / "fotos"
# Cabeça e ombros, em fração da foto: esquerda, topo, direita, base
AREA = {
    "IMG_8038.jpeg": (.12, .27, .96, .80),
    "IMG_8059.jpeg": (.05, .37, 1, .85),
    "IMG_7468.jpeg": (.24, .29, .92, .85),
    "IMG_6456.jpeg": (.16, .31, .98, .84),
}

opcoes = ort.SessionOptions()
opcoes.enable_cpu_mem_arena = False
opcoes.enable_mem_pattern = False
sessao = ort.InferenceSession(sys.argv[1], opcoes, providers=["CPUExecutionProvider"])
(FOTOS / "recortes").mkdir(exist_ok=True)
for nome in sys.argv[2:] or AREA:
    a, b, c, d = AREA[nome]
    im = ImageOps.exif_transpose(Image.open(FOTOS / nome)).convert("RGB")
    im = im.crop((int(a * im.width), int(b * im.height), int(c * im.width), int(d * im.height)))
    x = np.asarray(im.resize((1024, 1024), Image.Resampling.LANCZOS), np.float32) / 255
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).astype(np.float32).transpose(2, 0, 1)[None]
    y = sessao.run(None, {sessao.get_inputs()[0].name: x})[0].squeeze()
    y = 1 / (1 + np.exp(-y))
    alfa = Image.fromarray((y * 255).astype("uint8")).resize(im.size, Image.Resampling.LANCZOS)
    alfa = np.asarray(alfa, float) / 255
    # Tira a cor do fundo antigo que vaza entre os fios
    frente = estimate_foreground_ml(np.asarray(im, float) / 255, alfa)
    rgba = np.dstack([frente, alfa]).clip(0, 1)
    destino = FOTOS / "recortes" / (Path(nome).stem + ".png")
    Image.fromarray((rgba * 255).round().astype("uint8")).save(destino)
    print(destino, im.size)
