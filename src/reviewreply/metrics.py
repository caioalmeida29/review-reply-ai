"""
Indicadores: a automação está de fato cobrindo o buraco?

Perguntas que o painel responde, por loja e na rede:
1. Taxa de resposta = respondidas / total no período.
2. Taxa de resposta das elegíveis (4 e 5 estrelas): é o que a automação ataca.
3. Taxa de resposta das negativas (1 a 3 com texto): separada, porque é
   onde a ausência de resposta mais pesa.
4. Tempo mediano até a resposta, em horas.
5. Cobertura da automação = respondidas pela automação / respondidas.

Sempre antes x depois do início da automação, para o número ter contra o
que comparar. Mediana, não média: uma resposta dada três semanas depois não
deve esconder que o normal virou "no mesmo dia".
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from statistics import median


@dataclass(frozen=True)
class Registro:
    loja_id: str
    fonte: str
    nota: int
    tem_texto: bool
    criado_em: datetime
    respondida_em: datetime | None
    respondida_por: str   # "loja" | "automacao" | ""


def carregar_historico(caminho: str) -> list:
    regs = []
    with open(caminho, encoding="utf-8", newline="") as f:
        for l in csv.DictReader(f):
            regs.append(Registro(
                loja_id=l["loja_id"],
                fonte=l["fonte"],
                nota=int(l["nota"]),
                tem_texto=l["tem_texto"] == "1",
                criado_em=datetime.fromisoformat(l["criado_em"]),
                respondida_em=datetime.fromisoformat(l["respondida_em"]) if l["respondida_em"] else None,
                respondida_por=l["respondida_por"],
            ))
    return regs


def _taxa(parte: int, total: int):
    return round(100.0 * parte / total, 1) if total else None


def resumo(regs: list) -> dict:
    total = len(regs)
    resp = [r for r in regs if r.respondida_em]
    eleg = [r for r in regs if r.nota >= 4]
    neg = [r for r in regs if r.nota <= 3 and r.tem_texto]
    horas = [(r.respondida_em - r.criado_em).total_seconds() / 3600 for r in resp]
    auto = [r for r in resp if r.respondida_por == "automacao"]
    return {
        "total": total,
        "respondidas": len(resp),
        "taxa_resposta": _taxa(len(resp), total),
        "taxa_elegiveis": _taxa(sum(1 for r in eleg if r.respondida_em), len(eleg)),
        "taxa_negativas": _taxa(sum(1 for r in neg if r.respondida_em), len(neg)),
        "negativas_sem_resposta": sum(1 for r in neg if not r.respondida_em),
        "tempo_mediano_h": round(median(horas), 1) if horas else None,
        "cobertura_automacao": _taxa(len(auto), len(resp)),
    }


def indicadores(regs: list, inicio: str, lojas: dict) -> dict:
    corte = inicio[:10]
    antes = [r for r in regs if r.criado_em.date().isoformat() < corte]
    depois = [r for r in regs if r.criado_em.date().isoformat() >= corte]

    por_loja = []
    for loja_id in sorted({r.loja_id for r in regs}):
        a = resumo([r for r in antes if r.loja_id == loja_id])
        d = resumo([r for r in depois if r.loja_id == loja_id])
        nome = lojas[loja_id].nome if loja_id in lojas else loja_id
        por_loja.append({"loja_id": loja_id, "nome": nome, "antes": a, "depois": d})

    meses = {}
    for r in regs:
        meses.setdefault(r.criado_em.strftime("%Y-%m"), []).append(r)
    serie = [{"mes": m, **resumo(rs)} for m, rs in sorted(meses.items())]

    return {"inicio": corte, "rede": {"antes": resumo(antes), "depois": resumo(depois)},
            "por_loja": por_loja, "mensal": serie}
