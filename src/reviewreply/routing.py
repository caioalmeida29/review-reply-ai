"""
Roteamento: cada avaliação avisa o canal da loja certa, sempre por ID.

Nome de canal muda (loja renomeada, canal unificado, acento acrescentado).
Postar pelo nome quebra em silêncio no dia da renomeação e, pior, a falha
de envio pode impedir que a avaliação seja marcada como vista, gerando
repetição. ID não muda em renomeação.

Loja não reconhecida não é descartada: vai para o canal central.
Negativa e tema sensível também vão para o canal central de negativas.
"""

from __future__ import annotations

from .model import SEM_RESPOSTA, SO_PESSOA, ItemFila
from .policy import CONFIG_PADRAO, Config


def canais_para(item: ItemFila, lojas: dict, config: Config = CONFIG_PADRAO) -> list:
    r = item.review
    if item.decisao == SEM_RESPOSTA and (r.ja_respondida or r.criado_em[:10] < config.inicio_automacao):
        return []  # já tratada ou histórico: não é notícia para ninguém
    loja = lojas.get(r.loja_id)
    canais = [loja.canal_loja] if loja else [config.canal_central]
    if item.classificacao.sentimento != "positiva" or item.decisao == SO_PESSOA:
        canais.append(config.canal_negativas)
    return canais
