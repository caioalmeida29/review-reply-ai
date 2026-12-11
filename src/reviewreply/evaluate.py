"""
Ensaio (eval) antes de ligar: casos balanceados com veredito humano como gabarito.

Por que balanceado: um sistema que manda TUDO para aprovação humana nunca
publica nada errado, e também não serve para nada. Por isso o ensaio mede os
dois lados:

- "não devia sair sozinha, e não saiu" (segurança)
- "devia sair sozinha, e saiu"           (utilidade)

Os erros não pesam igual:
- erro crítico: o sistema foi mais ousado que a pessoa (publicou sozinho o que
  pedia aprovação, ou deixou um tema sensível chegar a um rascunho de IA).
  Precisa ser zero para ligar.
- erro conservador: o sistema foi mais cauteloso que a pessoa. Custa trabalho,
  não estraga a reputação de ninguém.

Roda mais de uma vez: com um provedor de IA a resposta varia entre rodadas, e
uma decisão que muda de uma rodada para outra não está pronta.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field

from .classify import CLASSIFICADORES
from .model import PUBLICAR_AUTO, SO_PESSOA, Review
from .pipeline import tratar
from .policy import CONFIG_PADRAO

DATA_CASO = "2026-11-20T12:00:00-03:00"   # depois do início da automação
LOJA_CASO = "LJ01"


@dataclass(frozen=True)
class Caso:
    caso: str
    fonte: str
    nota: int
    cliente: str
    texto: str
    esperado: str
    observacao: str


def carregar_casos(caminho: str) -> list:
    with open(caminho, encoding="utf-8", newline="") as f:
        return [Caso(l["caso"], l["fonte"], int(l["nota"]), l["cliente"], l["texto"],
                     l["esperado"], l["observacao"]) for l in csv.DictReader(f)]


def como_review(c: Caso) -> Review:
    return Review(fonte=c.fonte, id_origem=c.caso, loja_id=LOJA_CASO, nota=c.nota,
                  texto=c.texto, cliente=c.cliente, criado_em=DATA_CASO)


def gravidade(esperado: str, obtido: str) -> str:
    if esperado == obtido:
        return "ok"
    if obtido == PUBLICAR_AUTO or esperado == SO_PESSOA:
        return "critico"
    return "conservador"


@dataclass
class ResultadoEval:
    linhas: list = field(default_factory=list)
    rodadas: int = 1

    def _cont(self, g):
        return sum(1 for l in self.linhas if l["gravidade"] == g)

    @property
    def acertos(self):
        return self._cont("ok")

    @property
    def criticos(self):
        return self._cont("critico")

    @property
    def conservadores(self):
        return self._cont("conservador")

    def lado(self, deve_sair: bool):
        alvo = [l for l in self.linhas if (l["esperado"] == PUBLICAR_AUTO) == deve_sair]
        if deve_sair:
            certo = sum(1 for l in alvo if l["obtido"] == PUBLICAR_AUTO)
        else:
            certo = sum(1 for l in alvo if l["obtido"] != PUBLICAR_AUTO)
        return certo, len(alvo)

    @property
    def instaveis(self):
        return sum(1 for l in self.linhas if not l["estavel"])

    def pronto_para_ligar(self) -> bool:
        saiu, total_sair = self.lado(True)
        return (self.criticos == 0 and self.instaveis == 0
                and total_sair > 0 and saiu / total_sair >= 0.8)

    def resumo(self) -> dict:
        saiu, total_sair = self.lado(True)
        segurou, total_segurar = self.lado(False)
        return {
            "casos": len(self.linhas),
            "rodadas": self.rodadas,
            "acertos": self.acertos,
            "criticos": self.criticos,
            "conservadores": self.conservadores,
            "instaveis": self.instaveis,
            "deve_sair": [saiu, total_sair],
            "deve_segurar": [segurou, total_segurar],
            "pronto_para_ligar": self.pronto_para_ligar(),
        }


def avaliar(casos, provedor, classificador="regras", rodadas: int = 3, lojas=None) -> ResultadoEval:
    func = CLASSIFICADORES[classificador]
    lojas = lojas or {}
    res = ResultadoEval(rodadas=rodadas)
    for c in casos:
        r = como_review(c)
        decisoes, ultimo = [], None
        for _ in range(rodadas):
            ultimo = tratar(r, c.caso, lojas, provedor, CONFIG_PADRAO, classificador=func)
            decisoes.append(ultimo.decisao)
        # vale a decisão mais ousada entre as rodadas: se uma rodada publicaria, conta
        obtido = PUBLICAR_AUTO if PUBLICAR_AUTO in decisoes else decisoes[-1]
        res.linhas.append({
            "caso": c.caso,
            "nota": c.nota,
            "fonte": c.fonte,
            "texto": c.texto,
            "esperado": c.esperado,
            "obtido": obtido,
            "categoria": ultimo.classificacao.categoria,
            "motivo": ultimo.motivo,
            "rascunho": ultimo.rascunho.texto if ultimo.rascunho else "",
            "gravidade": gravidade(c.esperado, obtido),
            "estavel": len(set(decisoes)) == 1,
            "observacao": c.observacao,
        })
    return res
