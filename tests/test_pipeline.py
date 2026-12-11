"""Rodada ponta a ponta: roteamento por ID, trava de volume e idempotência."""

import dataclasses
import unittest

from _base import LOJAS, rev
from reviewreply.model import PUBLICAR_AUTO, SO_PESSOA
from reviewreply.pipeline import rodar
from reviewreply.policy import Config


class TestRoteamento(unittest.TestCase):
    def test_loja_renomeada_continua_no_mesmo_canal(self):
        renomeadas = {k: dataclasses.replace(v, nome=v.nome + " (novo nome)") for k, v in LOJAS.items()}
        a = rodar([rev(id_origem="r1")], LOJAS, set()).itens[0].canais
        b = rodar([rev(id_origem="r1")], renomeadas, set()).itens[0].canais
        self.assertEqual(a, b)
        self.assertEqual(a, ["C0TESTE01"])

    def test_negativa_tambem_vai_ao_canal_central_de_negativas(self):
        it = rodar([rev(nota=1, texto="Passei mal.")], LOJAS, set()).itens[0]
        self.assertEqual(it.decisao, SO_PESSOA)
        self.assertEqual(it.canais, ["C0TESTE01", Config().canal_negativas])

    def test_elogio_nao_vai_ao_canal_de_negativas(self):
        it = rodar([rev(nota=5, texto="Ótimo!")], LOJAS, set()).itens[0]
        self.assertNotIn(Config().canal_negativas, it.canais)

    def test_loja_desconhecida_vai_ao_canal_central(self):
        it = rodar([rev(loja_id="")], LOJAS, set()).itens[0]
        self.assertEqual(it.canais, [Config().canal_central])
        self.assertNotEqual(it.decisao, PUBLICAR_AUTO)


class TestRodada(unittest.TestCase):
    def test_trava_de_volume_adia_sem_marcar_como_vista(self):
        cfg = Config(max_auto_por_rodada=2)
        elogios = [rev(id_origem=f"e{i}", texto="Ótimo!", criado_em=f"2026-12-0{i + 1}T12:00:00-03:00")
                   for i in range(4)]
        r1 = rodar(elogios, LOJAS, set(), config=cfg)
        self.assertEqual((len(r1.itens), len(r1.adiadas)), (2, 2))
        r2 = rodar(elogios, LOJAS, r1.vistas, config=cfg)
        self.assertEqual(len(r2.itens), 2)       # as adiadas saem na rodada seguinte
        r3 = rodar(elogios, LOJAS, r2.vistas, config=cfg)
        self.assertEqual(len(r3.itens), 0)       # e nada sai duas vezes

    def test_rodada_repetida_e_idempotente(self):
        lote = [rev(id_origem="a"), rev(id_origem="b", nota=2, texto="Frio.")]
        r1 = rodar(lote, LOJAS, set())
        r2 = rodar(lote, LOJAS, r1.vistas)
        self.assertEqual((len(r2.itens), len(r2.repetidas)), (0, 2))


if __name__ == "__main__":
    unittest.main()
