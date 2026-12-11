"""
Uma rodada da automação, ponta a ponta:

  avaliações normalizadas
    -> dedupe (impressão digital durável contra o conjunto já visto)
    -> triagem (categoria pelo conteúdo)
    -> rascunho (provedor plugável)
    -> trava de voz
    -> decisão (sai sozinha / aprovação / só pessoa / sem resposta)
    -> trava de volume
    -> roteamento por ID de canal

Só entram no conjunto de "vistas" as avaliações que foram de fato tratadas.
As que a trava de volume adiou ficam de fora e voltam na próxima rodada.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .classify import classificar
from .dedupe import filtrar_novas, impressao_duravel
from .model import PUBLICAR_AUTO, ItemFila
from .policy import CONFIG_PADRAO, Config, decidir
from .providers import ProvedorRegras
from .routing import canais_para
from .voice import GUIA_PADRAO, checar_resposta


@dataclass
class ResultadoRodada:
    itens: list = field(default_factory=list)
    repetidas: list = field(default_factory=list)   # (review, impressao)
    adiadas: list = field(default_factory=list)     # ItemFila barrados pela trava de volume
    vistas: set = field(default_factory=set)        # conjunto atualizado

    def contagem(self) -> dict:
        c = {}
        for it in self.itens:
            c[it.decisao] = c.get(it.decisao, 0) + 1
        return c


def tratar(review, impressao, lojas, provedor, config=CONFIG_PADRAO, guia=GUIA_PADRAO,
           classificador=classificar) -> ItemFila:
    c = classificador(review)
    rascunho = provedor.rascunhar(review, c)
    problemas = checar_resposta(rascunho.texto, review, guia) if rascunho and rascunho.texto else []
    decisao, motivo = decidir(review, c, rascunho, problemas, config)
    item = ItemFila(review, impressao, c, decisao, motivo, rascunho, problemas)
    item.canais = canais_para(item, lojas, config)
    return item


def rodar(reviews, lojas, vistas, provedor=None, config: Config = CONFIG_PADRAO,
          guia=GUIA_PADRAO, impressao=impressao_duravel) -> ResultadoRodada:
    provedor = provedor or ProvedorRegras(guia)
    novas, repetidas = filtrar_novas(reviews, vistas, impressao)
    res = ResultadoRodada(repetidas=repetidas, vistas=set(vistas))

    autos = 0
    for review, fp in sorted(novas, key=lambda x: x[0].criado_em):
        item = tratar(review, fp, lojas, provedor, config, guia)
        if item.decisao == PUBLICAR_AUTO:
            if autos >= config.max_auto_por_rodada:
                res.adiadas.append(item)
                continue
            autos += 1
        res.itens.append(item)
        res.vistas.add(fp)
    return res

