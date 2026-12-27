"""Tons ilustrativos; o HEX informado no rolo prevalece sobre a referência."""

import re

SEM_COR = {"", "não especificada", "sem cor definida (low cost)", "variada (outlet)"}

# Mantém a ordem do mostruário inicial, inclusive as variações de acabamento.
AMOSTRAS = [
    ("Branco", "PLA Velvet", "f7f8ff"),
    ("Branco Aurora", "PETG", "fffefa"),
    ("Branco Off White", "PLA Velvet", "eeeae0"),
    ("Cinza Claro", "PLA Velvet", "b7bdc6"),
    ("Cinza Grafite", "PLA Velvet", "56565a"),
    ("Bege Caucasiano", "PLA Velvet", "f3d2bf"),
    ("Marrom Cappuccino", "PLA Velvet", "c89a7c"),
    ("Marrom", "PLA Velvet", "684337"),
    ("Preto", "PLA Velvet", "242429"),
    ("Preto", "PLA Evo", "19191e"),
    ("Amarelo", "PLA Velvet", "ffce03"),
    ("Laranja", "PLA Sólido", "ff690a"),
    ("Laranja Neon Translúcido", "PETG HF", "ff7410"),
    ("Vermelho", "PLA Velvet", "ed1232"),
    ("Vermelho Pulse", "PLA Premium", "cc1621"),
    ("Rosa", "PLA Sólido", "ff8fcb"),
    ("Roxo", "PLA Sólido", "b416d7"),
    ("Azul", "PLA Velvet", "0088ed"),
    ("Azul Petróleo", "PLA Premium", "065069"),
    ("Verde", "PLA V-Silk", "00a964"),
    ("Rosa Choque", "PLA V-Silk", "e60061"),
    ("Lilás", "PLA V-Silk", "7155da"),
    ("Cobre", "PLA V-Silk", "c67337"),
    ("Dourado", "PLA V-Silk", "ecb424"),
    ("Inox", "PLA V-Silk", "95a0b2"),
    ("Azul Safira", "PLA V-Silk", "2343c7"),
    ("Verde Neon", "PLA V-Silk", "9aed0c"),
    ("Azul Macaron", "PLA Velvet", "a5d8f1"),
    ("Lilás Macaron", "PLA Velvet", "d3b7ee"),
    ("Rosa Bebê", "PLA Velvet", "ffbdca"),
    ("Verde", "PLA Velvet", "00c691"),
    ("Verde Macaron", "PLA Velvet", "b0e6d0"),
    ("Verde Oliva", "PLA Velvet", "94a878"),
]
ORDEM = {(nome.casefold(), tipo.casefold()): i for i, (nome, tipo, _) in enumerate(AMOSTRAS)}
TONS = {nome.casefold(): tom for nome, _, tom in AMOSTRAS}
TONS.update({
    "azul cyan": "02c6ec", "branco dental": "f8faff", "marrom caramelo": "bb7132",
    "rosa púrpura": "b42c80", "verde tiffany": "03d9cb", "vermelho marsala": "812137",
    "amarelo macaron": "ffeba0", "fóssil": "bea991", "laranja macaron": "ff9670",
    "vermelho macaron": "f57a79", "alumínio": "b2b8bb", "azul bebê": "96ccef",
    "azul metalizado": "2762ba", "azul sky": "55bced", "azul titanium": "526885",
    "branco pérola": "edece6", "bronze": "a96d35", "champagne": "e9c896",
    "dourado ultra": "e79f16", "rosa ametista": "a352cc", "rosa salmão neon": "ff696e",
    "rose gold": "df9d8b", "verde bebê": "96efc2", "ametista": "a452cf",
    "prata": "babec7", "ouro": "e5b229", "crema marfil": "efe0c1", "gesso": "f8f7f2",
    "grafite": "505356", "marmorizado": "d4d3d0", "verde ardósia": "5a756e",
    "carvão": "363536", "pinus": "e0b97c", "tabaco": "704631", "azul netuno": "163264",
    "amarelo ouro translúcido": "ffbf10", "azul marinho translúcido": "1847a2",
    "branco blackout": "ffffff", "laranja translúcido": "ff8429", "natural translúcido": "e8e6dc",
    "rosa cereja neon translúcido": "ff3164", "roxo translúcido": "993ed5",
    "verde limão translúcido": "b6ee30", "verde neon translúcido": "61ea24",
    "vermelho translúcido": "e7262d", "amarelo neon highlighter": "e1ff18",
    "amarelo solar": "ffcc00", "areia duna": "d7b684", "azul céu": "87cef6",
    "azul horizonte": "2986df", "azul tiffany": "03b6c4", "azul vitral": "1c63ae",
    "bege natural": "edc69f", "cinza urbano": "8d9093", "crystal clear": "edf3f5",
    "galáxia glitter": "353045", "glow reactor": "cff6a2", "laranja energia": "fa6619",
    "laranja neon signal": "ff6424", "lilás lavanda": "b59ad8", "marrom terra": "7c4c33",
    "mármore carrara": "dfdfdf", "nude skin": "edba9d", "prata alumínio": "a6afb8",
    "preto eclipse": "19191d", "rosa blush": "f4a3b3", "rosa fúcsia": "ef147d",
    "rosa pop art": "ff478c", "rosê gold": "d99b86", "roxo cósmico": "7222b6",
    "verde abacate": "95bd34", "verde campo": "38ae46", "verde floresta": "15703e",
    "verde jade": "23b991", "verde musgo": "606d39", "verde noturno": "06473e",
    "vermelho racer": "f51c1c", "azul breeze": "a6d8f1", "baunilha cream": "fff3bc",
    "caramelo soft": "d9a16b", "fendy": "b3a196", "rosa marshmallow": "ffbfd7",
    "verde menta": "a7e7ca", "amarelo cetim": "ffcf18", "azul cetim": "1b76ca",
    "preto cetim": "232329", "vermelho cetim": "e51b34", "amarelo safety": "ffe003",
    "azul industrial": "00539f", "branco polar": "f5faff", "cinza técnico": "85898c",
    "preto carbono": "1e2024", "verde engineering": "008156", "vermelho alert": "ed2121",
    "azul meia-noite": "192659", "cobre elemento": "be6e42", "grafite luxo": "4c4c53",
    "lavanda serenity": "b398da", "marrom cacau": "633224", "ouro imperial": "dea82b",
    "prata lunar": "bac0c9", "pérola nacar": "f0e8da", "marrom café": "4a3127",
    "oceano azul": "0065a6", "amarelo cristal": "ffe034", "azul cristal": "2181d4",
    "branco leitoso": "f4f3ed", "laranja cristal": "ff8a25", "roxo violeta": "8336b7",
    "verde cristal": "23c06a", "vermelho cristal": "f22a2c",
})


def selecionar_cores(estoque):
    """Devolve só as informações públicas necessárias para o JPG."""
    grupos = {}
    ativos = estoque[estoque["status"].isin(["Aberto", "Fechado", "Ativo"])]
    for rolo in ativos.fillna("").itertuples():
        if not float(rolo.peso_atual_g or 0) > 0:
            continue
        nome = " ".join(rolo.cor_nome.split())
        tipo = " ".join(rolo.material.split())
        chave = nome.casefold(), tipo.casefold()
        if chave[0] in SEM_COR:
            continue
        # A consulta vem em ordem decrescente de ID. Prefira o primeiro HEX válido.
        tom = rolo.cor_hex.strip().lstrip("#")
        if re.fullmatch(r"[a-fA-F0-9]{6}([a-fA-F0-9]{2})?", tom):
            if chave not in grupos or not grupos[chave][2]:
                grupos[chave] = nome, tipo, tom[:6].lower()
        else:
            grupos.setdefault(chave, (nome, tipo, ""))
    cores, pendentes = [], []
    for chave in sorted(grupos, key=lambda k: (ORDEM.get(k, len(ORDEM)), k)):
        nome, tipo, tom = grupos[chave]
        if tom:
            tons = (tom,)
        elif chave in ORDEM:
            tons = (AMOSTRAS[ORDEM[chave]][2],)
        else:
            tons = tuple(TONS.get(c) for c in re.split(r" com | / ", chave[0]))
        if all(tons):
            cores.append((nome, tipo, tons))
        else:
            pendentes.append(nome)
    return tuple(cores), pendentes
