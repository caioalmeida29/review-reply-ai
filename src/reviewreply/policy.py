"""
Regra de quem decide. Toda a política mora aqui, em código legível, e não
dentro do prompt da IA.

Princípio: só sai sozinho o que é elogio limpo, com rascunho aprovado na trava
de voz, numa fonte que aceita resposta por API, e sem nenhuma voz (regra ou IA)
dizendo o contrário. Todo o resto tem uma pessoa no caminho.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import (
    APROVACAO,
    ELOGIO_LIMPO,
    NEGATIVA_SEM_TEXTO,
    NEGATIVA_SENSIVEL,
    PUBLICAR_AUTO,
    SEM_RESPOSTA,
    SO_PESSOA,
    Classificacao,
    Rascunho,
    Review,
)


@dataclass(frozen=True)
class Config:
    inicio_automacao: str = "2026-11-01"      # antes disso é histórico: nunca responde
    max_auto_por_rodada: int = 10             # trava de volume (o excedente fica para a próxima)
    fontes_que_publicam: tuple = ("google",)  # o marketplace não tem API de resposta
    canal_negativas: str = "C0DEMONEG01"      # canal central de negativas (ID fictício)
    canal_central: str = "C0DEMOCEN01"        # loja não reconhecida cai aqui (ID fictício)


CONFIG_PADRAO = Config()


def decidir(r: Review, c: Classificacao, rascunho: Rascunho | None, problemas_voz: list,
            config: Config = CONFIG_PADRAO) -> tuple:
    """Devolve (decisao, motivo)."""
    if r.ja_respondida:
        return SEM_RESPOSTA, "já respondida na fonte (uma resposta por avaliação)"
    if r.criado_em[:10] < config.inicio_automacao:
        return SEM_RESPOSTA, "anterior ao início da automação: histórico não é respondido"
    if c.categoria == NEGATIVA_SENSIVEL:
        return SO_PESSOA, c.motivo
    if "suspeito" in c.temas:
        return SO_PESSOA, c.motivo
    if c.categoria == NEGATIVA_SEM_TEXTO:
        return SEM_RESPOSTA, c.motivo
    if rascunho is None or not rascunho.texto:
        return SO_PESSOA, "provedor não devolveu rascunho válido: na dúvida, pessoa"
    if rascunho.categoria_ia == NEGATIVA_SENSIVEL:
        return SO_PESSOA, "a IA viu tema sensível: vale a leitura mais cautelosa"

    if c.categoria != ELOGIO_LIMPO:
        return APROVACAO, c.motivo
    if rascunho.categoria_ia not in (None, ELOGIO_LIMPO):
        return APROVACAO, f"regra viu elogio limpo, IA viu {rascunho.categoria_ia}: vale a mais cautelosa"
    if problemas_voz:
        return APROVACAO, "rascunho reprovado na trava de voz: " + "; ".join(problemas_voz)
    if not r.loja_id:
        return APROVACAO, "loja não reconhecida: ninguém publica sem saber a unidade"
    if r.fonte not in config.fontes_que_publicam:
        return APROVACAO, "fonte sem API de resposta: rascunho pronto, a equipe publica no portal"
    return PUBLICAR_AUTO, "elogio limpo, rascunho aprovado na trava"
