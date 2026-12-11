"""Ensaio com gabarito humano e indicadores."""

import os
import unittest
from datetime import datetime, timedelta

from _base import DATA
from reviewreply.evaluate import avaliar, carregar_casos
from reviewreply.metrics import Registro, indicadores, resumo
from reviewreply.providers import ProvedorRegras


class ProvedorQueNuncaResponde:
    """Manda tudo para pessoa: nunca erra para o lado perigoso, e não serve."""

    def rascunhar(self, r, c):
        return None


class TestEnsaio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.casos = carregar_casos(os.path.join(DATA, "eval", "casos.csv"))

    def test_gabarito_e_balanceado(self):
        esperados = [c.esperado for c in self.casos]
        self.assertGreaterEqual(esperados.count("publicar_auto"), 10)
        self.assertGreaterEqual(len(esperados) - esperados.count("publicar_auto"), 10)

    def test_regras_passam_sem_erro_critico(self):
        res = avaliar(self.casos, ProvedorRegras(), "regras", rodadas=2)
        self.assertEqual(res.criticos, 0)
        self.assertTrue(res.pronto_para_ligar())

    def test_contraprova_so_estrela_reprova(self):
        res = avaliar(self.casos, ProvedorRegras(), "ingenuo", rodadas=1)
        self.assertGreater(res.criticos, 0)
        self.assertFalse(res.pronto_para_ligar())

    def test_contraprova_tudo_para_pessoa_reprova(self):
        res = avaliar(self.casos, ProvedorQueNuncaResponde(), "regras", rodadas=1)
        self.assertEqual(res.criticos, 0)
        self.assertEqual(res.lado(True)[0], 0)
        self.assertFalse(res.pronto_para_ligar())


def reg(loja, nota, horas, por="loja", mes=12, texto=True):
    criado = datetime(2026, mes, 1, 12)
    if horas is None:
        return Registro(loja, "google", nota, texto, criado, None, "")
    return Registro(loja, "google", nota, texto, criado, criado + timedelta(hours=horas), por)


class TestIndicadores(unittest.TestCase):
    def test_resumo_taxas_e_mediana(self):
        regs = [reg("L", 5, 1, "automacao"), reg("L", 5, 3, "automacao"), reg("L", 2, 100),
                reg("L", 1, None), reg("L", 5, None)]
        s = resumo(regs)
        self.assertEqual(s["taxa_resposta"], 60.0)
        self.assertEqual(s["taxa_elegiveis"], 66.7)
        self.assertEqual(s["taxa_negativas"], 50.0)
        self.assertEqual(s["tempo_mediano_h"], 3.0)   # a mediana não se deixa puxar pelas 100 h
        self.assertEqual(s["cobertura_automacao"], 66.7)

    def test_periodo_vazio_nao_vira_zero(self):
        s = resumo([])
        self.assertIsNone(s["taxa_resposta"])
        self.assertIsNone(s["tempo_mediano_h"])

    def test_antes_e_depois_do_corte(self):
        regs = [reg("L", 5, None, mes=10), reg("L", 5, 1, "automacao", mes=11)]
        ind = indicadores(regs, "2026-11-01", {})
        self.assertEqual(ind["rede"]["antes"]["taxa_resposta"], 0.0)
        self.assertEqual(ind["rede"]["depois"]["taxa_resposta"], 100.0)


if __name__ == "__main__":
    unittest.main()
