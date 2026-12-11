"""Normalização: duas fontes, um formato."""

import unittest

from _base import LOJAS
from reviewreply.normalize import DadoInvalido, normalizar_delivery, normalizar_google


class TestNormalize(unittest.TestCase):
    def test_google_nota_por_extenso_e_loja_pela_ficha(self):
        r = normalizar_google({"reviewId": "g1", "locationId": "loc-1002", "starRating": "FOUR",
                               "comment": " Bom ", "reviewer": {"displayName": "Ana Lima"},
                               "createTime": "2026-12-01T10:00:00-03:00"}, LOJAS)
        self.assertEqual((r.nota, r.loja_id, r.texto, r.id_origem), (4, "LJ02", "Bom", "g1"))
        self.assertFalse(r.ja_respondida)

    def test_google_ja_respondida(self):
        r = normalizar_google({"reviewId": "g2", "locationId": "loc-1001", "starRating": "FIVE",
                               "createTime": "2026-12-01T10:00:00-03:00",
                               "reviewReply": {"comment": "Obrigado!"}}, LOJAS)
        self.assertTrue(r.ja_respondida)

    def test_delivery_nota_texto_e_sem_id(self):
        r = normalizar_delivery({"merchantId": "mkt-501", "rating": "4.0", "comment": None,
                                 "customer": {"name": ""}, "createdAt": "2026-12-01T20:00:00-03:00"}, LOJAS)
        self.assertEqual((r.nota, r.texto, r.id_origem, r.loja_id), (4, "", "", "LJ01"))

    def test_loja_desconhecida_nao_some(self):
        r = normalizar_google({"reviewId": "g3", "locationId": "loc-0000", "starRating": "FIVE",
                               "createTime": "2026-12-01T10:00:00-03:00"}, LOJAS)
        self.assertEqual(r.loja_id, "")

    def test_nota_invalida_bloqueia(self):
        for ruim in ("4.5", "0", "SIX", None):
            with self.assertRaises(DadoInvalido):
                normalizar_delivery({"merchantId": "mkt-501", "rating": ruim,
                                     "createdAt": "2026-12-01T20:00:00-03:00"}, LOJAS)


if __name__ == "__main__":
    unittest.main()
