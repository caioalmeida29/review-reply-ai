"""
Guia de voz da marca + trava de saída.

O guia é configuração (vira o prompt do provedor de IA e as regras do gerador
offline). A trava roda DEPOIS do rascunho, qualquer que seja o provedor: um
texto que viola o guia nunca sai sozinho, desce para aprovação humana com o
problema apontado. A IA escreve; quem garante o limite é código.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .model import Review
from .texto import frases, normalizar


@dataclass(frozen=True)
class GuiaVoz:
    marca: str = "Cantina Exemplo"
    max_frases: int = 3
    max_caracteres: int = 420
    palavras_banidas: tuple = ("uhul", "show", "top", "valeu", "review", "feedbackzinho")
    promessas_proibidas: tuple = ("desconto", "cupom", "brinde", "cortesia", "reembolso", "estorno",
                                  "gratis", "de graca", "por nossa conta")
    regras_texto: tuple = field(default=(
        "Português do Brasil, caloroso e um degrau acima do informal. Sem gíria.",
        "Uma a três frases. Cite o que a pessoa elogiou ou criticou; nada genérico.",
        "Use só o primeiro nome do cliente, quando houver. Nunca cite funcionário pelo nome.",
        "Sem travessão. Use ponto ou vírgula.",
        "Sem assinatura: o nome da loja já aparece no perfil.",
        "Nunca prometa desconto, brinde, reembolso ou qualquer compensação em público.",
        "Varie abertura e fechamento: duas respostas seguidas não podem começar igual.",
        "Em reclamação: reconheça o ponto, diga que foi levado à gerência da unidade e convide a voltar. "
        "Não discuta, não explique demais, não culpe o cliente.",
        "Diga 'avaliação', não 'review'. Emoji no máximo um, e só em elogio.",
        "Avaliação só com estrelas, sem texto: agradeça a nota. Não comente um texto que não existe.",
    ))


GUIA_PADRAO = GuiaVoz()

TRAVESSAO = chr(0x2014)
MEIA_RISCA = " " + chr(0x2013) + " "

# Avaliação só com estrelas não tem o que "ler": a resposta não pode fingir que tem.
_FALA_DE_TEXTO = (r"\b(?:ler|lemos|leu|lendo|comentario|comentarios|relato|palavras|"
                  r"o que (?:voce )?(?:escreveu|disse|contou)|mensagem)\b")

_GATILHOS_FUNCIONARIO =r"(?:garcom|garconete|atendente|gerente|entregador|pel[oa]|com [oa])"


def nomes_de_funcionario(texto_review: str) -> list:
    """Nomes próprios que o cliente citou ao falar de alguém da equipe."""
    nomes = []
    palavras = re.findall(r"\S+", texto_review or "")
    for i, p in enumerate(palavras[:-1]):
        if re.fullmatch(_GATILHOS_FUNCIONARIO, normalizar(p)) or (
            i > 0 and re.fullmatch(_GATILHOS_FUNCIONARIO, normalizar(palavras[i - 1] + " " + p))
        ):
            seguinte = re.sub(r"[^\wÀ-ÿ]", "", palavras[i + 1])
            if seguinte[:1].isupper() and len(seguinte) > 2:
                nomes.append(seguinte)
    return nomes


def checar_resposta(texto: str, review: Review, guia: GuiaVoz = GUIA_PADRAO) -> list:
    """Lista de problemas. Lista vazia = pode seguir."""
    problemas = []
    if not texto or not texto.strip():
        return ["resposta vazia"]
    t = normalizar(texto)

    if TRAVESSAO in texto or MEIA_RISCA in texto:
        problemas.append("tem travessão")
    if len(texto) > guia.max_caracteres:
        problemas.append(f"longa demais ({len(texto)} caracteres)")
    if len(frases(texto)) > guia.max_frases:
        problemas.append(f"mais de {guia.max_frases} frases")
    for b in guia.palavras_banidas:
        if re.search(rf"\b{re.escape(b)}\b", t):
            problemas.append(f"palavra banida: {b}")
    for p in guia.promessas_proibidas:
        if p in t:
            problemas.append(f"promete compensação em público: {p}")
    if re.search(r"\[[^\]]*\]|\{[^}]*\}", texto):
        problemas.append("ficou marcador de modelo no texto")
    if re.search(r"(atenciosamente|^equipe |\n\s*equipe )", t):
        problemas.append("tem assinatura")

    if not (review.texto or "").strip() and re.search(_FALA_DE_TEXTO, t):
        problemas.append("fala de um texto que o cliente não escreveu (avaliação só com nota)")

    partes_nome = (review.cliente or "").split()
    for sobrenome in partes_nome[1:]:
        if len(sobrenome) > 2 and re.search(rf"\b{re.escape(normalizar(sobrenome))}\b", t):
            problemas.append("expõe o sobrenome do cliente")
            break
    for nome in nomes_de_funcionario(review.texto):
        if re.search(rf"\b{re.escape(normalizar(nome))}\b", t):
            problemas.append(f"cita funcionário pelo nome: {nome}")
    return problemas
