"""
Gera data/historico.csv: histórico SINTÉTICO de avaliações e respostas, para
os indicadores. Semente fixa, então o arquivo é reprodutível.

O cenário imita o padrão típico antes e depois da automação: antes, a loja
responde pouco e tarde; depois, elogio no Google sai em minutos e o resto
entra numa fila humana com tempo de resposta bem menor.

Uso: python scripts/gerar_historico.py
"""

import csv
import os
import random
from datetime import datetime, timedelta, timezone

SEMENTE = 2026
INICIO = datetime(2026, 5, 1, tzinfo=timezone(timedelta(hours=-3)))
FIM = datetime(2026, 12, 10, tzinfo=timezone(timedelta(hours=-3)))
GO_LIVE = datetime(2026, 11, 1, tzinfo=timezone(timedelta(hours=-3)))

# loja: (avaliações por dia, chance de a loja responder antes, chance na fila depois)
LOJAS = {
    "LJ01": (1.2, 0.45, 0.92),
    "LJ02": (1.0, 0.30, 0.85),
    "LJ03": (0.9, 0.38, 0.88),
    "LJ04": (0.6, 0.15, 0.70),
}


def nota_aleatoria(rng):
    return rng.choices([5, 4, 3, 2, 1], weights=[58, 20, 9, 6, 7])[0]


def main():
    rng = random.Random(SEMENTE)
    linhas = []
    dia = INICIO
    while dia <= FIM:
        for loja, (por_dia, p_antes, p_depois) in LOJAS.items():
            n = sum(1 for _ in range(3) if rng.random() < por_dia / 3)
            for _ in range(n):
                criado = dia + timedelta(hours=rng.randint(11, 22), minutes=rng.randint(0, 59))
                fonte = "google" if (loja == "LJ04" or rng.random() < 0.7) else "delivery"
                nota = nota_aleatoria(rng)
                tem_texto = rng.random() < (0.55 if nota >= 4 else 0.8)
                resp_em, por = None, ""
                if criado < GO_LIVE:
                    if rng.random() < p_antes:
                        resp_em, por = criado + timedelta(hours=rng.uniform(8, 240)), "loja"
                else:
                    elogio_auto = (fonte == "google" and nota >= 4 and (not tem_texto or rng.random() < 0.85))
                    if elogio_auto:
                        resp_em, por = criado + timedelta(hours=rng.uniform(0.3, 3)), "automacao"
                    elif nota <= 3 and not tem_texto:
                        pass  # só estrela: decisão de não responder
                    elif rng.random() < p_depois:
                        resp_em, por = criado + timedelta(hours=rng.uniform(2, 30)), "loja"
                linhas.append({
                    "loja_id": loja,
                    "fonte": fonte,
                    "nota": nota,
                    "tem_texto": 1 if tem_texto else 0,
                    "criado_em": criado.isoformat(timespec="minutes"),
                    "respondida_em": resp_em.isoformat(timespec="minutes") if resp_em else "",
                    "respondida_por": por,
                })
        dia += timedelta(days=1)

    destino = os.path.join(os.path.dirname(__file__), "..", "data", "historico.csv")
    with open(os.path.normpath(destino), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} avaliações sintéticas gravadas em data/historico.csv")


if __name__ == "__main__":
    main()
