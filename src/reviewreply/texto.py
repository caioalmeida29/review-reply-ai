"""Utilidades de texto: normalização para comparar e procurar termos."""

from __future__ import annotations

import re
import unicodedata


def sem_acento(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalizar(s: str) -> str:
    """Minúsculo, sem acento, espaços colapsados. Base para comparar e casar termos."""
    s = sem_acento(s).lower()
    return re.sub(r"\s+", " ", s).strip()


def contem_algum(texto_norm: str, termos) -> list:
    """Devolve os termos (já normalizados) presentes no texto normalizado."""
    return [t for t in termos if t in texto_norm]


def frases(s: str) -> list:
    partes = re.split(r"(?<=[.!?])\s+", (s or "").strip())
    return [p for p in partes if p]
