"""
Normalização: cada fonte chega num formato, o motor trabalha com um só.

- Google Business Profile: nota por extenso ("FIVE"), ID estável por avaliação,
  loja identificada pelo ID da ficha (location).
- Marketplace de delivery: nota numérica (às vezes "4.0"), SEM ID estável na
  exportação, nome do cliente que pode chegar vazio e ser preenchido horas depois.

Loja não reconhecida não é descartada: segue com loja_id vazio e o roteamento
manda para o canal central. Avaliação que some em silêncio é pior que avaliação
no lugar errado.
"""

from __future__ import annotations

import csv
import json

from .model import DELIVERY, GOOGLE, Loja, Review

NOTA_POR_EXTENSO = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5}


class DadoInvalido(ValueError):
    pass


def carregar_lojas(caminho: str) -> dict:
    lojas = {}
    with open(caminho, encoding="utf-8", newline="") as f:
        for linha in csv.DictReader(f):
            loja = Loja(
                loja_id=linha["loja_id"].strip(),
                nome=linha["nome"].strip(),
                google_location=linha["google_location"].strip(),
                delivery_merchant=linha["delivery_merchant"].strip(),
                canal_loja=linha["canal_loja"].strip(),
            )
            lojas[loja.loja_id] = loja
    return lojas


def _indice(lojas: dict, atributo: str) -> dict:
    return {getattr(l, atributo): l.loja_id for l in lojas.values() if getattr(l, atributo)}


def _nota(valor) -> int:
    if isinstance(valor, str) and valor.strip().upper() in NOTA_POR_EXTENSO:
        return NOTA_POR_EXTENSO[valor.strip().upper()]
    try:
        n = float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        raise DadoInvalido(f"nota ilegível: {valor!r}")
    if n != int(n) or not 1 <= n <= 5:
        raise DadoInvalido(f"nota fora da escala 1 a 5: {valor!r}")
    return int(n)


def _texto(valor) -> str:
    return (valor or "").strip()


def normalizar_google(bruto: dict, lojas: dict) -> Review:
    por_location = _indice(lojas, "google_location")
    resposta = bruto.get("reviewReply") or {}
    return Review(
        fonte=GOOGLE,
        id_origem=str(bruto["reviewId"]),
        loja_id=por_location.get(bruto.get("locationId", ""), ""),
        nota=_nota(bruto.get("starRating")),
        texto=_texto(bruto.get("comment")),
        cliente=_texto((bruto.get("reviewer") or {}).get("displayName")),
        criado_em=bruto["createTime"],
        ja_respondida=bool(_texto(resposta.get("comment"))),
    )


def normalizar_delivery(bruto: dict, lojas: dict) -> Review:
    por_merchant = _indice(lojas, "delivery_merchant")
    return Review(
        fonte=DELIVERY,
        id_origem="",  # a exportação não traz ID estável: dedupe vai por impressão digital
        loja_id=por_merchant.get(bruto.get("merchantId", ""), ""),
        nota=_nota(bruto.get("rating")),
        texto=_texto(bruto.get("comment")),
        cliente=_texto((bruto.get("customer") or {}).get("name")),
        criado_em=bruto["createdAt"],
        ja_respondida=bool(_texto(bruto.get("reply"))),
    )


def carregar_entrada(caminho_google: str, caminho_delivery: str, lojas: dict) -> list:
    reviews = []
    with open(caminho_google, encoding="utf-8") as f:
        for bruto in json.load(f)["reviews"]:
            reviews.append(normalizar_google(bruto, lojas))
    with open(caminho_delivery, encoding="utf-8") as f:
        for bruto in json.load(f):
            reviews.append(normalizar_delivery(bruto, lojas))
    return reviews
