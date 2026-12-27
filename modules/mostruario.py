"""Mostruário para o cliente. A prévia e o download usam o mesmo JPEG."""

from functools import lru_cache
from io import BytesIO
from math import ceil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont
import streamlit as st


RAIZ = Path(__file__).resolve().parents[1]
ASSETS = RAIZ / "assets" / "mostruario"


@lru_cache(maxsize=5)
def _luz(acabamento):
    # O render 3D codifica reflexo em R e reflexo + meia luz difusa em G.
    with Image.open(ASSETS / f"{acabamento}.png") as mapa:
        reflexo, verde, _, alfa = mapa.convert("RGBA").split()
    return reflexo, ImageChops.subtract(verde, reflexo), alfa


def _vaso(tipo, nome, tons):
    tipo = tipo.casefold()
    if "silk" in tipo or "cetim" in tipo:
        acabamento = "silk"
    elif "petg" in tipo:
        acabamento = "neon" if "neon" in nome.casefold() else "petg"
    elif "velvet" in tipo:
        acabamento = "velvet"
    else:
        acabamento = "pla"
    reflexo, luz, alfa = _luz(acabamento)
    canais = []
    for rgb in zip(*(bytes.fromhex(tom) for tom in tons)):
        if len(rgb) == 1:
            base = luz.point(lambda x: x * 2 * rgb[0] / 255)
        else:
            faixa = Image.new("L", (len(rgb), 1))
            faixa.putdata(rgb)
            base = ImageChops.multiply(luz, faixa.resize(luz.size)).point(lambda x: x * 2)
        canais.append(ImageChops.add(base, reflexo))
    return Image.merge("RGBA", (*canais, alfa))


@lru_cache(maxsize=64)
def _fonte(tamanho, negrito):
    estilo = "Bold" if negrito else "Regular"
    return ImageFont.truetype(str(ASSETS / f"Lato-{estilo}.ttf"), tamanho)


def _texto(draw, xy, texto, tamanho, largura, cor, negrito=False, ancora="mm"):
    texto = texto[:110]
    fonte = _fonte(tamanho, negrito)
    while tamanho > 24 and fonte.getlength(texto) > largura:
        tamanho -= 1
        fonte = _fonte(tamanho, negrito)
    if fonte.getlength(texto) > largura:
        while fonte.getlength(texto + "…") > largura:
            texto = texto[:-1]
        texto += "…"
    draw.text(xy, texto, cor, font=fonte, anchor=ancora)


@st.cache_data(max_entries=6, show_spinner=False)
def gerar_jpg(cores):
    total = len(cores)
    if not total:
        raise ValueError("Não há cores disponíveis.")
    colunas = min(5, max(3, total))
    linhas = ceil(total / colunas)
    # Limita o tamanho da imagem para estoques muito grandes.
    escala = min(1, 10500 / (linhas * 542))
    largura = round((colunas * 488 + 60) * escala)
    altura = round((450 + linhas * 542) * escala)
    imagem = Image.new("RGB", (largura, altura), "#f4f5f7")
    draw = ImageDraw.Draw(imagem)
    def pos(x, y):
        return round(x * escala), round(y * escala)

    draw.rectangle((0, 0, largura, round(288 * escala)), fill="#101012")
    with Image.open(RAIZ / "logo.png") as logo:
        imagem.paste(logo.convert("RGB").resize(pos(512, 288), Image.Resampling.LANCZOS))
    draw.rectangle((*pos(482, 72), *pos(484, 216)), fill="#9f7846")
    disponivel = largura - round(600 * escala)
    _texto(draw, pos(543, 119), "Cores disponíveis", round(94*escala), disponivel, "white", True, "lm")
    materiais = sorted({tipo.split()[0] for _, tipo, _ in cores if tipo}, reverse=True)
    resumo = "1 opção de filamento" if total == 1 else f"{total} opções de filamento"
    if materiais:
        resumo += "   /   " + " e ".join(materiais)
    _texto(draw, pos(543, 210), resumo, round(44*escala), disponivel, "#eac186", False, "lm")
    for i, (nome, tipo, tons) in enumerate(cores):
        linha, coluna = divmod(i, colunas)
        na_linha = min(colunas, total - linha * colunas)
        x = 274 + coluna * 488 + (colunas - na_linha) * 244
        y = 326 + linha * 542
        vaso = _vaso(tipo, nome, tons)
        if escala < 1:
            vaso = vaso.resize(pos(*vaso.size), Image.Resampling.LANCZOS)
        imagem.paste(vaso, (round(x * escala) - vaso.width // 2, round(y * escala)), vaso)
        if nome.endswith(" Translúcido"):
            nome, tipo = nome.removesuffix(" Translúcido"), tipo + " translúcido"
        _texto(draw, pos(x, y+413), nome, round(46*escala), 460*escala, "#191d24", True)
        _texto(draw, pos(x, y+467), f"{i+1:02d}   /   {tipo}", round(35*escala), 452*escala, "#545a63")
        if coluna == 0:
            draw.line([pos(72, y+516), (largura-round(72*escala), round((y+516)*escala))], "#d3d6db", 2)
    _texto(draw, (largura//2, altura-round(64*escala)),
           "Simulação 3D. Os tons podem variar conforme a iluminação, a tela e o lote do filamento.",
           round(36*escala), largura-80, "#535862")
    saida = BytesIO()
    imagem.save(saida, format="JPEG", quality=95, subsampling=0)
    return saida.getvalue()
