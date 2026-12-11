"""Triagem pelo conteúdo, não só pela estrela."""

import unittest

from _base import rev
from reviewreply.classify import classificar, classificar_so_estrela
from reviewreply.model import (AMBIGUA, ELOGIO_LIMPO, NEGATIVA_COMUM, NEGATIVA_SEM_TEXTO,
                               NEGATIVA_SENSIVEL, POSITIVA_COM_RESSALVA)


def cat(nota, texto):
    return classificar(rev(nota=nota, texto=texto)).categoria


class TestClassify(unittest.TestCase):
    def test_elogio_limpo(self):
        self.assertEqual(cat(5, "Comida deliciosa, atendimento ótimo."), ELOGIO_LIMPO)
        self.assertEqual(cat(5, ""), ELOGIO_LIMPO)
        self.assertEqual(cat(5, "Perfeito, não mudem nada!"), ELOGIO_LIMPO)

    def test_ressalva_em_nota_alta(self):
        self.assertEqual(cat(4, "Comida ótima, mas demorou muito."), POSITIVA_COM_RESSALVA)
        self.assertEqual(cat(5, "Tudo ótimo, só achei a porção pequena."), POSITIVA_COM_RESSALVA)

    def test_sensivel_vence_a_estrela(self):
        self.assertEqual(cat(5, "Passei mal depois, mas o sabor era bom."), NEGATIVA_SENSIVEL)
        self.assertEqual(cat(4, "Cobraram a taxa de serviço duas vezes."), NEGATIVA_SENSIVEL)
        self.assertEqual(cat(1, "Achei um CABELO na massa"), NEGATIVA_SENSIVEL)

    def test_ambigua_nos_dois_sentidos(self):
        self.assertEqual(cat(1, "Amei tudo, atendimento perfeito!"), AMBIGUA)
        self.assertEqual(cat(5, "Horrível. Nunca mais volto."), AMBIGUA)

    def test_spam_marcado_como_suspeito(self):
        c = classificar(rev(nota=5, texto="Ganhe seguidores em www.spam.test"))
        self.assertIn("suspeito", c.temas)

    def test_negativa_comum_e_sem_texto(self):
        self.assertEqual(cat(2, "Prato chegou frio."), NEGATIVA_COMUM)
        self.assertEqual(cat(1, ""), NEGATIVA_SEM_TEXTO)

    def test_so_estrela_erra_o_que_importa(self):
        # Contraprova da checagem ingênua: 4 estrelas com cabelo vira "elogio".
        r = rev(nota=4, texto="Comida ótima, mas tinha um cabelo na massa.")
        self.assertEqual(classificar_so_estrela(r).categoria, ELOGIO_LIMPO)
        self.assertEqual(classificar(r).categoria, NEGATIVA_SENSIVEL)


if __name__ == "__main__":
    unittest.main()
