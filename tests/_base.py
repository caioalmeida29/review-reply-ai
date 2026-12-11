"""Fábricas de dados para os testes."""

import os

from reviewreply.model import Loja, Review

RAIZ = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(RAIZ, "data")

LOJAS = {
    "LJ01": Loja("LJ01", "Unidade Norte", "loc-1001", "mkt-501", "C0TESTE01"),
    "LJ02": Loja("LJ02", "Unidade Sul", "loc-1002", "mkt-502", "C0TESTE02"),
}


def rev(nota=5, texto="", cliente="Ana", fonte="google", id_origem="x1", loja_id="LJ01",
        criado_em="2026-12-05T12:00:00-03:00", ja_respondida=False):
    return Review(fonte, id_origem, loja_id, nota, texto, cliente, criado_em, ja_respondida)
