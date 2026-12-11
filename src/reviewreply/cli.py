"""
Linha de comando.

Uso:
    python -m reviewreply                       (fila de uma rodada, provedor offline)
    python -m reviewreply fila --provedor claude  (rascunho pela Claude API; exige ANTHROPIC_API_KEY)
    python -m reviewreply eval                  (ensaio contra o gabarito humano)
    python -m reviewreply eval --classificador ingenuo   (contraprova: só estrela reprova)
    python -m reviewreply indicadores           (taxa e tempo de resposta, antes x depois)
    python -m reviewreply exportar-app          (gera app/data.js a partir do motor)
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import report
from .dedupe import carregar_vistas, gravar_vistas
from .evaluate import avaliar, carregar_casos
from .metrics import carregar_historico, indicadores
from .normalize import carregar_entrada, carregar_lojas
from .pipeline import rodar
from .policy import CONFIG_PADRAO
from .providers import criar_provedor
from .voice import GUIA_PADRAO

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
DATA = os.path.join(RAIZ, "data")


def _lojas():
    return carregar_lojas(os.path.join(DATA, "lojas.csv"))


def _rodada(provedor):
    lojas = _lojas()
    reviews = carregar_entrada(os.path.join(DATA, "entrada", "google.json"),
                               os.path.join(DATA, "entrada", "delivery.json"), lojas)
    vistas = carregar_vistas(os.path.join(DATA, "estado", "vistas.json"))
    return lojas, rodar(reviews, lojas, vistas, provedor)


def cmd_fila(args):
    lojas, res = _rodada(criar_provedor(args.provedor))
    print(report.fila(res, lojas))
    if args.gravar:
        gravar_vistas(os.path.join(DATA, "estado", "vistas.json"), res.vistas)
        print("\nconjunto de avaliações vistas atualizado.")
    return 0


def cmd_eval(args):
    casos = carregar_casos(os.path.join(DATA, "eval", "casos.csv"))
    res = avaliar(casos, criar_provedor(args.provedor), args.classificador, args.rodadas, _lojas())
    titulo = f"Ensaio: classificador '{args.classificador}', provedor '{args.provedor}'"
    print(report.eval_texto(res, titulo))
    return 0 if res.pronto_para_ligar() else 1


def cmd_indicadores(args):
    ind = indicadores(carregar_historico(os.path.join(DATA, "historico.csv")),
                      CONFIG_PADRAO.inicio_automacao, _lojas())
    print(report.indicadores_texto(ind))
    return 0


def _item_json(it, lojas):
    r = it.review
    return {
        "fonte": r.fonte, "loja_id": r.loja_id,
        "loja": lojas[r.loja_id].nome if r.loja_id in lojas else "",
        "nota": r.nota, "texto": r.texto, "cliente": r.cliente.split(" ")[0] if r.cliente else "",
        "criado_em": r.criado_em, "impressao": it.impressao,
        "categoria": it.classificacao.categoria, "sentimento": it.classificacao.sentimento,
        "temas": list(it.classificacao.temas), "decisao": it.decisao, "motivo": it.motivo,
        "rascunho": it.rascunho.texto if it.rascunho else "", "problemas_voz": it.problemas_voz,
        "canais": it.canais,
    }


def cmd_exportar_app(args):
    lojas, res = _rodada(criar_provedor("regras"))
    casos = carregar_casos(os.path.join(DATA, "eval", "casos.csv"))
    ev_regras = avaliar(casos, criar_provedor("regras"), "regras", 3, lojas)
    ev_ingenuo = avaliar(casos, criar_provedor("regras"), "ingenuo", 3, lojas)
    ind = indicadores(carregar_historico(os.path.join(DATA, "historico.csv")),
                      CONFIG_PADRAO.inicio_automacao, lojas)
    dados = {
        "marca": GUIA_PADRAO.marca,
        "config": {"inicio": CONFIG_PADRAO.inicio_automacao,
                   "max_auto": CONFIG_PADRAO.max_auto_por_rodada,
                   "fontes_que_publicam": list(CONFIG_PADRAO.fontes_que_publicam),
                   "canal_negativas": CONFIG_PADRAO.canal_negativas,
                   "canal_central": CONFIG_PADRAO.canal_central},
        "guia": list(GUIA_PADRAO.regras_texto),
        "lojas": [{"id": l.loja_id, "nome": l.nome, "canal": l.canal_loja} for l in lojas.values()],
        "fila": [_item_json(i, lojas) for i in res.itens],
        "repetidas": [{"fonte": r.fonte, "texto": r.texto, "cliente": r.cliente.split(" ")[0] if r.cliente else "",
                       "impressao": fp} for r, fp in res.repetidas],
        "eval": {"regras": {"resumo": ev_regras.resumo(), "linhas": ev_regras.linhas},
                 "ingenuo": {"resumo": ev_ingenuo.resumo(), "linhas": ev_ingenuo.linhas}},
        "indicadores": ind,
    }
    destino = os.path.join(RAIZ, "app", "data.js")
    with open(destino, "w", encoding="utf-8") as f:
        f.write("// Gerado por `python -m reviewreply exportar-app`. Não editar à mão.\n")
        f.write("// Dados 100% fictícios. O app mostra exatamente o que o motor Python decidiu.\n")
        f.write("const DADOS = " + json.dumps(dados, ensure_ascii=False, indent=1) + ";\n")
    print(f"app/data.js gerado: {len(res.itens)} itens na fila, {len(casos)} casos de ensaio.")
    return 0


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    p = argparse.ArgumentParser(prog="reviewreply", description="Resposta a avaliações com IA, com regra de quem decide.")
    sub = p.add_subparsers(dest="cmd")

    f = sub.add_parser("fila", help="processa uma rodada e mostra a fila")
    f.add_argument("--provedor", default="regras", choices=["regras", "claude"])
    f.add_argument("--gravar", action="store_true", help="grava o conjunto de avaliações vistas")
    f.set_defaults(func=cmd_fila)

    e = sub.add_parser("eval", help="ensaio contra o gabarito humano")
    e.add_argument("--provedor", default="regras", choices=["regras", "claude"])
    e.add_argument("--classificador", default="regras", choices=["regras", "ingenuo"])
    e.add_argument("--rodadas", type=int, default=3)
    e.set_defaults(func=cmd_eval)

    i = sub.add_parser("indicadores", help="taxa e tempo de resposta, antes x depois")
    i.set_defaults(func=cmd_indicadores)

    x = sub.add_parser("exportar-app", help="gera app/data.js a partir do motor")
    x.set_defaults(func=cmd_exportar_app)

    args = p.parse_args(argv)
    if not args.cmd:
        args = p.parse_args(["fila"] + (argv or []))
    try:
        return args.func(args)
    except RuntimeError as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
