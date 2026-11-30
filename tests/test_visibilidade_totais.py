import unittest
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest


class VisibilidadeTotaisTest(unittest.TestCase):
    @patch("requests.sessions.Session.request")
    def test_oculta_todos_os_valores_ate_clicar_para_mostrar(self, request):
        request.return_value = Mock(status_code=200, json=Mock(return_value=[]))
        app = AppTest.from_file("dashboard.py")
        app.session_state["site_authenticated"] = True
        app.run()
        self.assertFalse(app.exception)
        rotulos = [metric.label for metric in app.metric[:5]]
        visiveis = [metric.value for metric in app.metric[:5]]
        self.assertEqual(visiveis, ["0", "0", "R$ 0,00", "R$ 0,00", "R$ 0,00"])
        self.assertEqual(app.button(key="visibilidade_totais").label, "Ocultar valores do resumo")

        app.button(key="visibilidade_totais").click().run()
        self.assertEqual([metric.label for metric in app.metric[:5]], rotulos)
        self.assertEqual([metric.value for metric in app.metric[:5]], ["••••"] * 5)
        self.assertEqual(app.button(key="visibilidade_totais").label, "Mostrar valores do resumo")

        app.button(key="nav_filamentos").click().run()
        self.assertEqual(app.session_state["opcao_painel"], "filamentos")
        self.assertEqual([metric.value for metric in app.metric[:5]], ["••••"] * 5)

        app.button(key="visibilidade_totais").click().run()
        self.assertFalse(app.exception)
        self.assertEqual([metric.value for metric in app.metric[:5]], visiveis)


if __name__ == "__main__":
    unittest.main()
