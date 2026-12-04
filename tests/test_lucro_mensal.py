import unittest
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest


class LucroMensalTest(unittest.TestCase):
    @patch("requests.sessions.Session.request")
    def test_divide_lucro_do_mes_por_consultor_e_respeita_a_busca(self, request):
        pedidos = [
            {"id": 1, "cliente": "Pedido A", "consultor": "Renato",
             "data_solicitacao": "01/12/2026", "custo_rs": 50, "preco_venda_rs": 500},
            {"id": 2, "cliente": "Pedido B", "consultor": "Isaac",
             "data_solicitacao": "02/12/2026", "custo_rs": 70, "preco_venda_rs": 370},
            {"id": 3, "cliente": "Pedido C", "consultor": "Outro",
             "data_solicitacao": "03/11/2026", "custo_rs": 20, "preco_venda_rs": 10},
        ]
        request.side_effect = lambda method, url, **kwargs: Mock(
            status_code=200, json=Mock(return_value=pedidos if "/encomendas?" in url else []),
        )
        app = AppTest.from_file("dashboard.py")
        app.session_state["site_authenticated"] = True
        app.run()
        self.assertFalse(app.exception)

        dezembro = next(e.label for e in app.expander if e.label.startswith("Dezembro/2026"))
        self.assertIn(r":blue[Renato R\$ 450,00] + :green[Isaac R\$ 300,00] = R\$ 750,00", dezembro)
        self.assertNotIn("Outros", dezembro)
        novembro = next(e.label for e in app.expander if e.label.startswith("Novembro/2026"))
        self.assertIn(r"+ Outros R\$ -10,00 = R\$ -10,00", novembro)

        next(w for w in app.text_input if w.label == "Buscar").input("Isaac").run()
        self.assertFalse(app.exception)
        dezembro_filtrado = next(e.label for e in app.expander if e.label.startswith("Dezembro/2026"))
        self.assertIn(r":blue[Renato R\$ 0,00] + :green[Isaac R\$ 300,00] = R\$ 300,00", dezembro_filtrado)
        self.assertFalse(any(e.label.startswith("Novembro/2026") for e in app.expander))


if __name__ == "__main__":
    unittest.main()
