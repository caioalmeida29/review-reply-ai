"""
Triagem: o que a avaliação É, lida pelo conteúdo e não só pela estrela.

A estrela sozinha engana nos dois sentidos:
- 4 estrelas com "comida ótima, mas demorou 50 minutos" não pode receber um
  "obrigado, volte sempre" automático. É elogio com ressalva.
- 1 estrela com "amei tudo, perfeito" provavelmente é clique errado. Responder
  com pedido de desculpas soa absurdo. É ambígua.

Tema sensível (saúde, higiene, cobrança, entrega não recebida, discriminação,
conduta grave, menção jurídica) vence qualquer estrela: vai para pessoa.

`classificar_so_estrela` existe só como contraste: é a checagem ingênua que o
ensaio (eval) reprova.
"""

from __future__ import annotations

import re

from .model import (
    AMBIGUA,
    ELOGIO_LIMPO,
    NEGATIVA_COMUM,
    NEGATIVA_SEM_TEXTO,
    NEGATIVA_SENSIVEL,
    POSITIVA_COM_RESSALVA,
    Classificacao,
    Review,
)
from .texto import contem_algum, normalizar

# Temas sensíveis: nunca no automático, nunca rascunho de IA.
SENSIVEIS = {
    "higiene": ["cabelo", "barata", "inseto", "mosca", "bicho", "corpo estranho", "plastico no",
                "estragad", "azed", "vencid", "mofo", "cru por dentro", "frango cru", "sujo", "suja"],
    "saude": ["passei mal", "passamos mal", "passou mal", "intoxica", "vomit", "diarreia", "alergi",
              "hospital", "pronto socorro"],
    "discriminacao": ["racis", "preconceit", "discrimin", "homofob", "machis"],
    "cobranca": ["cobrado", "cobraram", "cobranca", "estorno", "reembolso", "dinheiro de volta",
                 "duas vezes no cartao", "taxa de servico"],
    "entrega": ["nao recebi", "nao chegou", "nunca chegou", "veio faltando", "faltou o ", "faltou a ",
                "entregaram errado", "lacre", "violado"],
    "conduta": ["gritou", "ameac", "assedi", "agredi", "humilh"],
    "juridico": ["procon", "advogad", "processar", "justica"],
}

# Ressalva dentro de um elogio.
RESSALVA_REGEX = [
    r"\bmas\b", r"\bporem\b", r"\bpena que\b", r"\bso achei\b", r"\bso que\b", r"\bdemor",
    r"\bfri[oa]\b", r"\bpoderia\b", r"\bdeixou a desejar\b", r"\bcar[oa]\b", r"\bsalgad",
    r"\bbarulh", r"\batras", r"\bmelhorar\b", r"\bnao gostei\b", r"\bsem sal\b", r"\bpequen",
    r"\bveio errado\b", r"\bfaltou\b",
]

# Negativo forte (em nota alta = ambíguo) e sinais de spam / fora de contexto.
NEGATIVO_FORTE = ["pessim", "horrivel", "nunca mais", "decepcion", "nojo", "lixo", "absurdo",
                  "vergonha", "pior "]
SUSPEITO = ["http", "www.", "siga meu", "ganhe ", "concorrente", "cupom no meu perfil"]

# Elogio puro (em nota baixa = provável clique errado).
ELOGIO_PURO = ["perfeito", "amei", "maravilhos", "excelente", "impecavel", "recomendo", "nota 10",
               "melhor "]

# Sinais explícitos de queixa (tema neutro como "atendimento" não conta).
SINAIS_QUEIXA = ["demor", "frio", "fria", "pequen", "caro", "sem sal", "salgad", "sem gosto", "grosseir",
                 "errado", "ruim", "nao gostei", "faltou", "atras", "esperamos", "mediano"]

# Temas para personalizar o rascunho.
TEMAS_ELOGIO = {
    "comida": ["comida", "prato", "massa", "lasanha", "risoto", "sabor", "delicios", "gostos",
               "saboros", "tempero", "molho"],
    "atendimento": ["atendiment", "garcom", "garconete", "equipe", "atencios", "simpatic", "educad"],
    "ambiente": ["ambiente", "aconcheg", "lugar", "decorac", "musica", "agradavel"],
    "entrega": ["entrega", "chegou rapido", "rapid", "quentinh", "embalagem", "bem embalad"],
    "sobremesa": ["sobremesa", "doce", "cafe", "pudim", "torta", "sorvete"],
}
TEMAS_QUEIXA = {
    "demora": ["demor", "espera", "atras", "lent"],
    "temperatura": ["frio", "fria", "morno", "morna"],
    "porcao": ["porcao", "pequen", "pouca", "quantidade"],
    "preco": ["caro", "cara ", "preco", "valor"],
    "sabor": ["sem sal", "salgad", "sem gosto", "sem sabor", "insoss", "sem tempero"],
    "atendimento": ["atendiment", "garcom", "garconete", "grosseir", "mal educad", "atendente"],
    "pedido": ["errado", "trocad", "diferente do pedido"],
    "ambiente": ["barulh", "lotad", "apertad"],
}


ROTULO_TEMA = {"saude": "saúde", "discriminacao": "discriminação", "cobranca": "cobrança",
               "juridico": "jurídico"}


def _temas(texto_norm: str, mapa: dict) -> tuple:
    return tuple(t for t, termos in mapa.items() if contem_algum(texto_norm, termos))


def _sentimento(nota: int) -> str:
    if nota >= 4:
        return "positiva"
    if nota == 3:
        return "neutra"
    return "negativa"


def temas_sensiveis(texto: str) -> tuple:
    return _temas(normalizar(texto), SENSIVEIS)


def classificar(r: Review) -> Classificacao:
    t = normalizar(r.texto)
    sent = _sentimento(r.nota)

    susp = contem_algum(t, SUSPEITO)
    if susp:
        return Classificacao(sent, AMBIGUA, ("suspeito",),
                             f"suspeita de spam ou fora de contexto ({susp[0].strip()}): pessoa avalia")

    sens = _temas(t, SENSIVEIS)
    if sens:
        return Classificacao(sent, NEGATIVA_SENSIVEL, sens,
                             f"tema sensível ({', '.join(ROTULO_TEMA.get(x, x) for x in sens)}): pessoa responde, qualquer estrela")

    if r.nota >= 4:
        if not t:
            return Classificacao(sent, ELOGIO_LIMPO, (), "só estrela, sem texto")
        forte = contem_algum(t, NEGATIVO_FORTE)
        if forte:
            return Classificacao(sent, AMBIGUA, (), f"nota alta com texto negativo ({forte[0].strip()})")
        ressalvas = [p for p in RESSALVA_REGEX if re.search(p, t)]
        if ressalvas:
            return Classificacao(sent, POSITIVA_COM_RESSALVA, _temas(t, TEMAS_QUEIXA),
                                 "elogio com crítica embutida: resposta genérica soaria descaso")
        return Classificacao(sent, ELOGIO_LIMPO, _temas(t, TEMAS_ELOGIO), "elogio sem ressalva")

    # nota 1 a 3
    if not t:
        return Classificacao(sent, NEGATIVA_SEM_TEXTO, (), "só estrela, sem texto: nada a que responder")
    elogio = contem_algum(t, ELOGIO_PURO)
    queixa = contem_algum(t, SINAIS_QUEIXA) or [p for p in RESSALVA_REGEX if re.search(p, t)]
    if elogio and not queixa and not contem_algum(t, NEGATIVO_FORTE):
        return Classificacao(sent, AMBIGUA, (), "nota baixa com texto de elogio: provável clique errado")
    return Classificacao(sent, NEGATIVA_COMUM, _temas(t, TEMAS_QUEIXA), "reclamação comum")


def classificar_so_estrela(r: Review) -> Classificacao:
    """Checagem ingênua, só para contraste no ensaio. Não usar em produção."""
    sent = _sentimento(r.nota)
    if r.nota >= 4:
        return Classificacao(sent, ELOGIO_LIMPO, (), "nota 4 ou 5")
    if not r.texto.strip():
        return Classificacao(sent, NEGATIVA_SEM_TEXTO, (), "nota baixa sem texto")
    return Classificacao(sent, NEGATIVA_COMUM, (), "nota 1 a 3")


CLASSIFICADORES = {"regras": classificar, "ingenuo": classificar_so_estrela}
