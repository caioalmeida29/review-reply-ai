"""
Dedupe: nunca processar (nem alertar, nem responder) a mesma avaliação duas vezes.

Duas impressões digitais convivem aqui para o contraste ficar testável:

- `impressao_ingenua`: loja | data | nota | cliente | texto. Parece completa,
  mas quebra quando um campo muda depois da primeira leitura. No marketplace,
  o nome do cliente chega vazio e é preenchido horas depois: a mesma avaliação
  ganha uma impressão nova e é tratada como inédita (repost no canal).

- `impressao_duravel`: usa o ID da fonte quando ele existe e é estável
  (Google). Sem ID, usa só os campos que não mudam depois de publicados:
  loja | data | nota | texto normalizado. O cliente fica de fora de propósito.

O conjunto de impressões já vistas é o "marco" da automação. Comparar por
pertencimento ao conjunto (e não por "data da última rodada") faz a dedupe
sobreviver a reinício, atraso da fonte e reprocessamento.
"""

from __future__ import annotations

import hashlib
import json
import os

from .model import Review
from .texto import normalizar


def _hash(*partes) -> str:
    bruto = "|".join(str(p) for p in partes)
    return hashlib.sha1(bruto.encode("utf-8")).hexdigest()[:16]


def impressao_ingenua(r: Review) -> str:
    return _hash(r.fonte, r.loja_id, r.criado_em, r.nota, r.cliente, r.texto)


def impressao_duravel(r: Review) -> str:
    if r.id_origem:
        return f"{r.fonte}:{r.id_origem}"
    return f"{r.fonte}:" + _hash(r.loja_id, r.criado_em, r.nota, normalizar(r.texto))


def filtrar_novas(reviews, vistas: set, impressao=impressao_duravel):
    """Separa novas e repetidas. Também barra repetição dentro do mesmo lote."""
    novas, repetidas = [], []
    ja = set(vistas)
    for r in reviews:
        fp = impressao(r)
        if fp in ja:
            repetidas.append((r, fp))
        else:
            ja.add(fp)
            novas.append((r, fp))
    return novas, repetidas


def carregar_vistas(caminho: str) -> set:
    if not os.path.exists(caminho):
        return set()
    with open(caminho, encoding="utf-8") as f:
        return set(json.load(f).get("vistas", []))


def gravar_vistas(caminho: str, vistas: set) -> None:
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump({"vistas": sorted(vistas)}, f, ensure_ascii=False, indent=2)
        f.write("\n")
