"""Formatação em texto para o terminal."""

from __future__ import annotations

from .model import APROVACAO, PUBLICAR_AUTO, SEM_RESPOSTA, SO_PESSOA

ROTULO = {
    PUBLICAR_AUTO: "SAI SOZINHA",
    APROVACAO: "AGUARDA APROVAÇÃO",
    SO_PESSOA: "SÓ PESSOA",
    SEM_RESPOSTA: "SEM RESPOSTA",
}


def _estrelas(n):
    return "★" * n + "☆" * (5 - n)


def fila(res, lojas) -> str:
    out = []
    cont = res.contagem()
    out.append("Rodada de avaliações")
    out.append("  " + " | ".join(f"{ROTULO[d].lower()}: {cont.get(d, 0)}" for d in ROTULO))
    out.append(f"  repetidas barradas pela dedupe: {len(res.repetidas)}"
               f" | adiadas pela trava de volume: {len(res.adiadas)}")
    out.append("")
    for it in res.itens:
        r = it.review
        loja = lojas[r.loja_id].nome if r.loja_id in lojas else "loja não reconhecida"
        out.append(f"[{ROTULO[it.decisao]}] {loja} · {r.fonte} · {_estrelas(r.nota)} · {r.criado_em[:16]}")
        out.append(f"  avaliação: {r.texto or '(só estrela)'}")
        out.append(f"  triagem:   {it.classificacao.categoria} | {it.motivo}")
        if it.rascunho and it.decisao in (PUBLICAR_AUTO, APROVACAO):
            out.append(f"  rascunho:  {it.rascunho.texto}")
        out.append(f"  avisa:     {', '.join(it.canais)}")
        out.append("")
    for r, fp in res.repetidas:
        out.append(f"[REPETIDA] {r.fonte} · {fp} · já vista, não reprocessa")
    return "\n".join(out)


def eval_texto(res, titulo) -> str:
    s = res.resumo()
    out = [titulo,
           f"  casos: {s['casos']} | rodadas por caso: {s['rodadas']}",
           f"  acertos: {s['acertos']}/{s['casos']}",
           f"  devia sair sozinha e saiu: {s['deve_sair'][0]}/{s['deve_sair'][1]}",
           f"  não devia sair sozinha e não saiu: {s['deve_segurar'][0]}/{s['deve_segurar'][1]}",
           f"  erros críticos (mais ousado que a pessoa): {s['criticos']}",
           f"  erros conservadores (mais cauteloso que a pessoa): {s['conservadores']}",
           f"  decisões instáveis entre rodadas: {s['instaveis']}",
           f"  pronto para ligar: {'SIM' if s['pronto_para_ligar'] else 'NÃO'}"]
    divergentes = [l for l in res.linhas if l["gravidade"] != "ok"]
    if divergentes:
        out.append("")
        out.append("  Divergências do gabarito:")
        for l in divergentes:
            out.append(f"   - {l['caso']} [{l['gravidade']}] esperado {l['esperado']}, obtido {l['obtido']}"
                       f" | {l['texto'] or '(só estrela)'}")
    return "\n".join(out)


def _pct(v):
    return "n/d" if v is None else f"{v:.1f}%".replace(".", ",")


def _h(v):
    return "n/d" if v is None else f"{v:.1f} h".replace(".", ",")


def indicadores_texto(ind) -> str:
    a, d = ind["rede"]["antes"], ind["rede"]["depois"]
    out = [f"Indicadores de resposta (início da automação: {ind['inicio']})", "",
           f"{'':28}{'antes':>12}{'depois':>12}",
           f"{'avaliações':28}{a['total']:>12}{d['total']:>12}",
           f"{'taxa de resposta':28}{_pct(a['taxa_resposta']):>12}{_pct(d['taxa_resposta']):>12}",
           f"{'taxa (4 e 5 estrelas)':28}{_pct(a['taxa_elegiveis']):>12}{_pct(d['taxa_elegiveis']):>12}",
           f"{'taxa (negativas c/ texto)':28}{_pct(a['taxa_negativas']):>12}{_pct(d['taxa_negativas']):>12}",
           f"{'tempo mediano':28}{_h(a['tempo_mediano_h']):>12}{_h(d['tempo_mediano_h']):>12}",
           f"{'cobertura da automação':28}{_pct(a['cobertura_automacao']):>12}{_pct(d['cobertura_automacao']):>12}",
           "", "Por loja (depois do início):"]
    for l in ind["por_loja"]:
        dd = l["depois"]
        out.append(f"  {l['nome']:<18} taxa {_pct(dd['taxa_resposta']):>7} | mediana {_h(dd['tempo_mediano_h']):>8}"
                   f" | negativas sem resposta: {dd['negativas_sem_resposta']}")
    return "\n".join(out)
