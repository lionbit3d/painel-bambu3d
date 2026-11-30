import unittest
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest


class VisibilidadeTotaisTest(unittest.TestCase):
    @patch("requests.sessions.Session.request")
    def test_inicia_oculto_e_mantem_a_escolha_ao_trocar_de_aba(self, request):
        request.return_value = Mock(status_code=200, json=Mock(return_value=[]))
        app = AppTest.from_file("dashboard.py")
        app.session_state["site_authenticated"] = True
        app.run()
        self.assertFalse(app.exception)
        rotulos = [metric.label for metric in app.metric[:5]]
        self.assertEqual([metric.value for metric in app.metric[:5]], ["••••"] * 5)
        self.assertEqual(app.button(key="visibilidade_totais").label, "Mostrar valores do resumo")

        app.button(key="visibilidade_totais").click().run()
        self.assertEqual([metric.label for metric in app.metric[:5]], rotulos)
        visiveis = [metric.value for metric in app.metric[:5]]
        self.assertEqual(visiveis, ["0", "0", "R$ 0,00", "R$ 0,00", "R$ 0,00"])
        self.assertEqual(app.button(key="visibilidade_totais").label, "Ocultar valores do resumo")

        app.button(key="nav_filamentos").click().run()
        self.assertEqual(app.session_state["opcao_painel"], "filamentos")
        self.assertEqual([metric.value for metric in app.metric[:5]], visiveis)

        app.button(key="visibilidade_totais").click().run()
        self.assertFalse(app.exception)
        self.assertEqual([metric.value for metric in app.metric[:5]], ["••••"] * 5)


if __name__ == "__main__":
    unittest.main()
