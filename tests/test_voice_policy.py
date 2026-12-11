"""Trava de voz e regra de quem decide."""

import unittest

from _base import rev
from reviewreply.classify import classificar
from reviewreply.model import APROVACAO, PUBLICAR_AUTO, SEM_RESPOSTA, SO_PESSOA, Rascunho
from reviewreply.policy import decidir
from reviewreply.providers import ProvedorRegras
from reviewreply.voice import checar_resposta, nomes_de_funcionario

LIMPO = "Agradecemos a visita, Ana. Esperamos sua próxima visita."


class TestVoz(unittest.TestCase):
    def test_texto_limpo_passa(self):
        self.assertEqual(checar_resposta(LIMPO, rev()), [])

    def test_cada_regra_reprova(self):
        r = rev(cliente="Ana Lima", texto="Atendidos pela Marina, ótima.")
        casos = {
            "Obrigado " + chr(0x2014) + " volte sempre.": "travessão",
            "Valeu pela visita!": "banida",
            "Na próxima, um brinde por nossa conta.": "compensação",
            "Obrigado, Ana Lima!": "sobrenome",
            "A Marina vai adorar saber.": "funcionário",
            "Obrigado, [Nome]!": "marcador",
            "Um. Dois. Três. Quatro.": "frases",
        }
        for texto, esperado in casos.items():
            problemas = " ".join(checar_resposta(texto, r))
            self.assertIn(esperado, problemas, texto)

    def test_so_nota_nao_responde_texto_que_nao_existe(self):
        sem_texto = rev(nota=5, texto="", cliente="Rafael")
        com_texto = rev(nota=5, texto="Tudo ótimo.", cliente="Rafael")
        for resposta in ["Rafael, que bom ler isso! Volte sempre.",
                         "Obrigado pelo comentário, Rafael.",
                         "Adoramos o que você escreveu."]:
            self.assertIn("texto que o cliente não escreveu",
                          " ".join(checar_resposta(resposta, sem_texto)), resposta)
        self.assertEqual(checar_resposta("Rafael, que bom ler isso! Volte sempre.", com_texto), [])

    def test_gerador_offline_so_nota_agradece_a_nota(self):
        p = ProvedorRegras()
        for i, nome in enumerate(["Rafael", "Ana", "", "Cliente 123", "Bia", "Otávio", "Lu", "Sônia"]):
            for nota in (4, 5):
                r = rev(nota=nota, texto="", cliente=nome, id_origem=f"g-{i}-{nota}")
                rasc = p.rascunhar(r, classificar(r))
                self.assertEqual(checar_resposta(rasc.texto, r), [], rasc.texto)

    def test_extrai_nome_de_funcionario(self):
        self.assertEqual(nomes_de_funcionario("Fomos atendidos pelo Rodrigo, muito bom."), ["Rodrigo"])
        self.assertEqual(nomes_de_funcionario("Gostei pela comida."), [])

    def test_gerador_offline_respeita_o_guia(self):
        p = ProvedorRegras()
        for nota, texto in [(5, "Atendidos pelo Rodrigo, simpático."), (5, ""), (4, "Bom, mas demorou."),
                            (2, "Prato frio e caro."), (1, "Amei tudo!")]:
            r = rev(nota=nota, texto=texto, cliente="Regina Nunes")
            rasc = p.rascunhar(r, classificar(r))
            self.assertEqual(checar_resposta(rasc.texto, r), [], rasc.texto)


class TestPolitica(unittest.TestCase):
    def dec(self, r, rascunho="auto", problemas=()):
        c = classificar(r)
        if rascunho == "auto":
            rascunho = ProvedorRegras().rascunhar(r, c)
        return decidir(r, c, rascunho, list(problemas))[0]

    def test_so_elogio_limpo_no_google_sai_sozinho(self):
        self.assertEqual(self.dec(rev(nota=5, texto="Ótimo!")), PUBLICAR_AUTO)
        self.assertEqual(self.dec(rev(nota=5, texto="Ótimo!", fonte="delivery", id_origem="")), APROVACAO)

    def test_ressalva_e_negativa_vao_para_aprovacao(self):
        self.assertEqual(self.dec(rev(nota=4, texto="Bom, mas demorou.")), APROVACAO)
        self.assertEqual(self.dec(rev(nota=2, texto="Veio frio.")), APROVACAO)

    def test_sensivel_e_spam_so_pessoa(self):
        self.assertEqual(self.dec(rev(nota=5, texto="Passei mal.")), SO_PESSOA)
        self.assertEqual(self.dec(rev(nota=5, texto="Siga meu perfil www.x.test")), SO_PESSOA)

    def test_historico_e_ja_respondida_nao_respondem(self):
        self.assertEqual(self.dec(rev(criado_em="2026-09-01T10:00:00-03:00")), SEM_RESPOSTA)
        self.assertEqual(self.dec(rev(ja_respondida=True)), SEM_RESPOSTA)

    def test_falha_do_provedor_e_falha_segura(self):
        self.assertEqual(self.dec(rev(nota=5, texto="Ótimo!"), rascunho=None), SO_PESSOA)

    def test_ia_discorda_vale_a_mais_cautelosa(self):
        r = rev(nota=5, texto="Ótimo!")
        self.assertEqual(self.dec(r, Rascunho(LIMPO, "claude", "positiva_com_ressalva")), APROVACAO)
        self.assertEqual(self.dec(r, Rascunho(LIMPO, "claude", "negativa_sensivel")), SO_PESSOA)

    def test_trava_de_voz_derruba_o_automatico(self):
        r = rev(nota=5, texto="Ótimo!")
        self.assertEqual(self.dec(r, problemas=["tem travessão"]), APROVACAO)


if __name__ == "__main__":
    unittest.main()
