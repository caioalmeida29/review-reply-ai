"""Dedupe: impressão ingênua x durável (o nome do cliente chega depois)."""

import unittest

from _base import rev
from reviewreply.dedupe import filtrar_novas, impressao_duravel, impressao_ingenua


def delivery(cliente, nota=5, texto="Chegou quentinho."):
    return rev(nota=nota, texto=texto, cliente=cliente, fonte="delivery", id_origem="")


class TestDedupe(unittest.TestCase):
    def test_nome_preenchido_depois_ingenua_reposta(self):
        # Contraprova: a impressão ingênua trata a mesma avaliação como duas.
        primeira, depois = delivery(""), delivery("Lucas Andrade")
        novas, _ = filtrar_novas([primeira, depois], set(), impressao_ingenua)
        self.assertEqual(len(novas), 2)

    def test_nome_preenchido_depois_duravel_barra(self):
        primeira, depois = delivery(""), delivery("Lucas Andrade")
        novas, repetidas = filtrar_novas([primeira, depois], set(), impressao_duravel)
        self.assertEqual((len(novas), len(repetidas)), (1, 1))

    def test_avaliacao_diferente_passa(self):
        # O outro lado: dedupe não pode engolir avaliação nova parecida.
        a, b = delivery("", nota=5), delivery("", nota=4)
        novas, _ = filtrar_novas([a, b], set())
        self.assertEqual(len(novas), 2)

    def test_espaco_e_caixa_nao_criam_impressao_nova(self):
        a = delivery("", texto="Chegou quentinho.")
        b = delivery("", texto="  chegou   QUENTINHO. ")
        self.assertEqual(impressao_duravel(a), impressao_duravel(b))

    def test_google_usa_id_e_respeita_conjunto_visto(self):
        r = rev(id_origem="g-9")
        novas, repetidas = filtrar_novas([r], {"google:g-9"})
        self.assertEqual((len(novas), len(repetidas)), (0, 1))


if __name__ == "__main__":
    unittest.main()
