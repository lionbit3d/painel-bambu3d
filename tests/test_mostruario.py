from io import BytesIO
import unittest
from unittest.mock import patch

import pandas as pd
from PIL import Image
from streamlit.testing.v1 import AppTest

from modules.estoque_filamentos import salvar_alteracoes
from modules.mostruario import gerar_jpg
from modules.paleta import AMOSTRAS, selecionar_cores


def rolo(nome, tipo="PLA Velvet", **campos):
    return dict(cor_nome=nome, material=tipo, cor_hex="", status="Fechado",
                peso_atual_g=1000) | campos


class MostruarioTest(unittest.TestCase):
    def test_apenas_disponiveis_sem_repetir_e_separando_acabamento(self):
        df = pd.DataFrame([
            rolo("Preto"), rolo(" preto ", status="Aberto"), rolo("Preto", "PLA Evo"),
            rolo("Azul", status="Arquivado"), rolo("Verde", peso_atual_g=0),
            rolo("Variada (Outlet)"), rolo("Branco", status="Ativo"),
        ])
        cores, pendentes = selecionar_cores(df)
        self.assertEqual([c[:2] for c in cores], [
            ("Branco", "PLA Velvet"), ("Preto", "PLA Velvet"), ("Preto", "PLA Evo")
        ])
        self.assertEqual(pendentes, [])

    def test_hex_e_cores_personalizadas(self):
        df = pd.DataFrame([rolo("Azul"), rolo("Azul", cor_hex="#ABCDEF80"),
                           rolo("Local", cor_hex="ab1234"), rolo("Indefinida", cor_hex="xyz")])
        cores, pendentes = selecionar_cores(df)
        self.assertEqual([c[2] for c in cores], [("abcdef",), ("ab1234",)])
        self.assertEqual(pendentes, ["Indefinida"])

    def test_imagem_atual_e_baixa(self):
        df = pd.DataFrame([rolo(nome, tipo) for nome, tipo, _ in AMOSTRAS])
        cores, pendentes = selecionar_cores(df)
        self.assertFalse(pendentes)
        self.assertEqual(len(cores), 33)
        self.assertEqual(cores[25][0], "Azul Safira")
        with Image.open(BytesIO(gerar_jpg(cores))) as img:
            self.assertEqual(img.format, "JPEG")
            self.assertEqual(img.size, (2500, 4244))
            img.verify()
        df.loc[1:, "peso_atual_g"] = 0
        restantes, _ = selecionar_cores(df)
        self.assertEqual(restantes, cores[:1])
        self.assertNotEqual(gerar_jpg(cores), gerar_jpg(restantes))

    @patch("modules.estoque_filamentos.carregar_estoque")
    def test_download_usa_estoque_atual(self, carregar):
        carregar.return_value = pd.DataFrame([rolo("Verde Neon", "PLA V-Silk")]), ""
        app = AppTest.from_string(
            'from modules.estoque_filamentos import _mostrar_amostras\n'
            '_mostrar_amostras("https://example.invalid", {}, "teste")'
        ).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 1)
        carregar.return_value = pd.DataFrame([rolo("Verde Neon", peso_atual_g=0)]), ""
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 0)

    @patch("modules.estoque_filamentos.requests.patch")
    def test_editar_hex(self, gravar):
        original = pd.DataFrame([rolo("Azul", id=12, marca="Outros", observacao="", peso_inicial_g=1000)])
        salvar_alteracoes("", {}, original, original.assign(cor_hex="x"))
        gravar.assert_not_called()
        salvar_alteracoes("", {}, original, original.assign(cor_hex="#12ab34"))
        self.assertEqual(gravar.call_args.kwargs["json"]["cor_hex"], "12AB34")
