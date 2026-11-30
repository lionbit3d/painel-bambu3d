import unittest
from unittest.mock import Mock, patch

import pandas as pd
import requests
from streamlit.testing.v1 import AppTest

from modules.estoque_filamentos import (
    COLUNAS, STATUS_ARQUIVADO, aplicar_ajustes_quantidade, planejar_ajustes_quantidade,
    resumir_estoque,
)


class QuantidadeFilamentosTest(unittest.TestCase):
    def setUp(self):
        rolo = {
            "marca": "Voolt3D", "material": "PETG HF", "cor_nome": "Preto",
            "cor_hex": "000000", "status": "Fechado", "peso_inicial_g": 1000,
            "peso_atual_g": 1000, "observacao": "Observacao do rolo",
        }
        self.estoque = pd.DataFrame([
            {**rolo, "id": 1},
            {**rolo, "id": 2},
            {**rolo, "id": 3, "status": "Aberto", "peso_atual_g": 320},
            {**rolo, "id": 4, "status": STATUS_ARQUIVADO},
        ], columns=COLUNAS)
        bloqueio = patch("requests.sessions.Session.request", side_effect=AssertionError("Rede proibida no teste"))
        bloqueio.start()
        self.addCleanup(bloqueio.stop)

    def test_mostra_apenas_abertos_e_fechados_ativos(self):
        self.assertEqual(resumir_estoque(self.estoque)[["Estado", "Qtde"]].values.tolist(), [
            ["Aberto", 1], ["Fechado", 2],
        ])

    @patch("modules.estoque_filamentos.carregar_estoque")
    def test_indicador_conta_cores_distintas_identificadas_no_estoque_ativo(self, carregar):
        estoque = self.estoque.copy()
        estoque["cor_nome"] = ["Preto", " preto ", "Azul", "Vermelho"]
        estoque = pd.concat([
            estoque, estoque.iloc[[0]].assign(id=5, cor_nome="Variada (Outlet)"),
            estoque.iloc[[0]].assign(id=6, cor_nome=None),
        ], ignore_index=True)
        carregar.return_value = estoque, ""
        app = AppTest.from_string(
            'from modules.estoque_filamentos import render_estoque_filamentos\n'
            'render_estoque_filamentos("https://example.invalid", {})\n',
        ).run()
        self.assertFalse(app.exception)
        self.assertEqual({m.label: m.value for m in app.metric}, {
            "Total de rolos": "5", "Fechados": "4", "Abertos": "1", "Cores": "2",
        })

    def test_aumentar_aberto_preserva_tipo_cor_e_pesos(self):
        adicionar, arquivar = planejar_ajustes_quantidade(self.estoque, {0: 3})
        self.assertFalse(arquivar)
        self.assertEqual(len(adicionar), 2)
        self.assertEqual(adicionar[0]["peso_atual_g"], 320)
        self.assertEqual(adicionar[0]["cor_hex"], "000000")
        self.assertEqual(adicionar[0]["status"], "Aberto")
        self.assertNotIn("id", adicionar[0])
        self.assertEqual(adicionar[0]["observacao"], "")

    def test_reduzir_escolhe_os_mais_recentes_apenas_no_grupo(self):
        self.assertEqual(planejar_ajustes_quantidade(self.estoque, {1: 1}), ([], [2]))
        self.assertEqual(planejar_ajustes_quantidade(self.estoque, {1: 0}), ([], [2, 1]))

    def test_rejeita_quantidades_invalidas_antes_de_gravar(self):
        for valor in (-1, 1.5, float("nan"), 503):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                aplicar_ajustes_quantidade("https://example.invalid", {}, self.estoque, {1: valor})

    @patch("modules.estoque_filamentos.requests.patch")
    def test_reducao_arquiva_sem_apagar_historico(self, patch_estoque):
        patch_estoque.return_value = Mock(json=Mock(return_value=[{"id": 2}]))
        aviso, erro = aplicar_ajustes_quantidade("https://example.invalid", {}, self.estoque, {1: 1})
        self.assertTrue(aviso)
        self.assertFalse(erro)
        self.assertEqual(patch_estoque.call_args.kwargs["params"]["id"], "in.(2)")
        self.assertEqual(patch_estoque.call_args.kwargs["json"], {"status": STATUS_ARQUIVADO})

    @patch("modules.estoque_filamentos.requests.patch", side_effect=requests.ConnectionError)
    def test_falha_ao_arquivar_nao_aplica_aumento(self, _):
        aviso, erro = aplicar_ajustes_quantidade("https://example.invalid", {}, self.estoque, {0: 2, 1: 1})
        self.assertFalse(aviso)
        self.assertIn("Confira as quantidades atuais", erro)

    @patch("modules.estoque_filamentos.carregar_estoque")
    @patch("modules.estoque_filamentos.salvar_lote", return_value=True)
    def test_editor_principal_salva_a_quantidade(self, salvar, carregar):
        carregar.return_value = self.estoque, ""
        app = AppTest.from_string(
            'from modules.estoque_filamentos import render_estoque_filamentos\n'
            'render_estoque_filamentos("https://example.invalid", {})\n',
        ).run()
        self.assertFalse(app.exception)
        editor = app.dataframe[0]
        chave = editor.proto.id.rsplit("-", 1)[-1]
        self.assertIn("_qtde_", chave)
        self.assertIn('"disabled": true', editor.proto.columns)
        app.session_state[chave] = {"edited_rows": {1: {"Qtde": 4}}, "added_rows": [], "deleted_rows": []}
        next(button for button in app.button if button.label == "Salvar quantidades").click().run()
        self.assertFalse(app.exception)
        salvar.assert_called_once()
        self.assertEqual(len(salvar.call_args.args[2]), 2)

    @patch("modules.estoque_filamentos.carregar_estoque")
    @patch("modules.estoque_filamentos.requests.patch")
    def test_excluir_apenas_os_rolos_da_linha_marcada(self, patch_estoque, carregar):
        carregar.return_value = self.estoque, ""
        patch_estoque.return_value = Mock(json=Mock(return_value=[{"id": 2}, {"id": 1}]))
        app = AppTest.from_string(
            'from modules.estoque_filamentos import render_estoque_filamentos\n'
            'render_estoque_filamentos("https://example.invalid", {})\n',
        ).run()
        botao = lambda: next(b for b in app.button if b.label == "Excluir selecionados")
        botao().click().run()
        patch_estoque.assert_not_called()

        chave = app.dataframe[0].proto.id.rsplit("-", 1)[-1]
        app.session_state[chave] = {
            "edited_rows": {0: {"Qtde": 5}, 1: {"Excluir": True}},
            "added_rows": [], "deleted_rows": [],
        }
        botao().click().run()
        self.assertFalse(app.exception)
        patch_estoque.assert_called_once()
        self.assertEqual(patch_estoque.call_args.kwargs["params"]["id"], "in.(2,1)")
        self.assertEqual(patch_estoque.call_args.kwargs["json"], {"status": STATUS_ARQUIVADO})


if __name__ == "__main__":
    unittest.main()
