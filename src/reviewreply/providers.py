"""
Provedores de rascunho (plugáveis).

- `ProvedorRegras` (padrão): gerador offline por modelos de frase. Determinístico
  (a variação sai de um hash da avaliação), roda sem chave, sem rede. É o que os
  testes, o ensaio e a demonstração usam.
- `ProvedorClaude` (opcional): chama a Claude API com o guia de voz no prompt.
  Só liga com a variável de ambiente ANTHROPIC_API_KEY. A chave nunca fica no
  código nem em arquivo do repositório.

Contrato comum: `rascunhar(review, classificacao) -> Rascunho | None`.
`None` significa "não consegui": o pipeline trata como falha segura e manda
para pessoa. Nenhum provedor decide sozinho se algo é publicado.
"""

from __future__ import annotations

import hashlib
import json
import os
import re

from .model import (
    AMBIGUA,
    ELOGIO_LIMPO,
    NEGATIVA_COMUM,
    POSITIVA_COM_RESSALVA,
    Classificacao,
    Rascunho,
    Review,
)
from .voice import GUIA_PADRAO, GuiaVoz

CATEGORIAS_COM_RASCUNHO = (ELOGIO_LIMPO, POSITIVA_COM_RESSALVA, AMBIGUA, NEGATIVA_COMUM)


def primeiro_nome(cliente: str) -> str:
    partes = (cliente or "").strip().split()
    if not partes:
        return ""
    nome = partes[0]
    if re.search(r"\d", nome) or nome.lower() in {"cliente", "anonimo", "anônimo", "usuario", "usuário"}:
        return ""
    if len(nome) < 2:
        return ""
    return nome[:1].upper() + nome[1:].lower()


def _escolher(opcoes, semente: str, sal: str):
    h = int(hashlib.sha1((semente + sal).encode("utf-8")).hexdigest(), 16)
    return opcoes[h % len(opcoes)]


ABERTURAS_ELOGIO_NOME = [
    "{n}, que bom ler isso!",
    "Agradecemos a visita, {n}.",
    "{n}, ficamos muito felizes com a sua avaliação.",
    "Agradecemos o carinho, {n}.",
]
ABERTURAS_ELOGIO = [
    "Que bom ler isso!",
    "Agradecemos a visita e a avaliação.",
    "Ficamos muito felizes com a sua avaliação.",
    "Agradecemos o carinho.",
]
# Só estrelas, sem texto: agradece a nota, sem comentar o que a pessoa não escreveu.
ABERTURAS_SO_NOTA_NOME = [
    "{n}, agradecemos a sua nota.",
    "Agradecemos a avaliação, {n}.",
    "{n}, ficamos muito felizes com a sua nota.",
    "Agradecemos a visita e a nota, {n}.",
]
ABERTURAS_SO_NOTA = [
    "Agradecemos a sua nota.",
    "Agradecemos a avaliação.",
    "Ficamos muito felizes com a sua nota.",
    "Agradecemos a visita e a nota.",
]
FRASE_TEMA_ELOGIO = {
    "comida": "Saber que a comida agradou é o melhor retorno para a cozinha.",
    "atendimento": "Vamos repassar o elogio ao time do atendimento.",
    "ambiente": "Cuidamos do salão com atenção e é ótimo saber que fez diferença.",
    "entrega": "Bom saber que o pedido chegou do jeito certo.",
    "sobremesa": "Que bom que a sobremesa fechou bem a refeição.",
}
FECHAMENTOS = [
    "Esperamos sua próxima visita.",
    "Até a próxima!",
    "Volte sempre.",
    "Será um prazer receber você de novo.",
]

PONTO_RESSALVA = {
    "demora": "o tempo de espera",
    "temperatura": "a temperatura do prato",
    "porcao": "o tamanho da porção",
    "preco": "o preço",
    "sabor": "o tempero",
    "atendimento": "o atendimento",
    "pedido": "o pedido que veio diferente",
    "ambiente": "o conforto do salão",
}
QUEIXA = {
    "demora": "pela demora",
    "temperatura": "que o prato tenha chegado frio",
    "porcao": "que a porção não tenha correspondido ao esperado",
    "preco": "que a experiência não tenha valido o que você pagou",
    "sabor": "que o tempero não tenha agradado",
    "atendimento": "que o atendimento não tenha sido como deveria",
    "pedido": "que o pedido tenha vindo diferente do que você escolheu",
    "ambiente": "que o salão não estivesse confortável",
}


class ProvedorRegras:
    nome = "regras"

    def __init__(self, guia: GuiaVoz = GUIA_PADRAO):
        self.guia = guia

    def rascunhar(self, r: Review, c: Classificacao) -> Rascunho | None:
        if c.categoria not in CATEGORIAS_COM_RASCUNHO or "suspeito" in c.temas:
            return None
        semente = f"{r.fonte}|{r.id_origem}|{r.criado_em}|{r.texto}"
        n = primeiro_nome(r.cliente)
        fecho = _escolher(FECHAMENTOS, semente, "f")

        if c.categoria == ELOGIO_LIMPO and not (r.texto or "").strip():
            abertura = _escolher(ABERTURAS_SO_NOTA_NOME if n else ABERTURAS_SO_NOTA, semente, "a").format(n=n)
            return Rascunho(f"{abertura} {fecho}", self.nome)

        if c.categoria == ELOGIO_LIMPO:
            abertura = _escolher(ABERTURAS_ELOGIO_NOME if n else ABERTURAS_ELOGIO, semente, "a").format(n=n)
            temas = [t for t in c.temas if t in FRASE_TEMA_ELOGIO]
            if not r.texto or not temas:
                return Rascunho(f"{abertura} {fecho}", self.nome)
            return Rascunho(f"{abertura} {FRASE_TEMA_ELOGIO[temas[0]]} {fecho}", self.nome)

        if c.categoria == POSITIVA_COM_RESSALVA:
            ponto = next((PONTO_RESSALVA[t] for t in c.temas if t in PONTO_RESSALVA), "o que pode melhorar")
            inicio = f"{n}, agradecemos" if n else "Agradecemos"
            return Rascunho(
                f"{inicio} o elogio e também o retorno sobre {ponto}. "
                f"Já levamos o ponto à gerência da unidade. {fecho}",
                self.nome,
            )

        if c.categoria == NEGATIVA_COMUM:
            queixa = next((QUEIXA[t] for t in c.temas if t in QUEIXA), None)
            if queixa:
                corpo = f"sentimos muito {queixa}." if n else f"Sentimos muito {queixa}."
            else:
                corpo = ("lamentamos que a experiência não tenha sido a esperada." if n
                         else "Lamentamos que a experiência não tenha sido a esperada.")
            inicio = f"{n}, {corpo}" if n else corpo
            convite = _escolher([
                "Esperamos ter a chance de receber você de novo.",
                "Gostaríamos de uma nova oportunidade de atender você.",
                "Contamos com a sua próxima visita para mostrar o nosso padrão.",
            ], semente, "c")
            return Rascunho(f"{inicio} Seu relato já foi levado à gerência da unidade. {convite}", self.nome)

        # AMBIGUA: resposta curta e neutra; quem aprova decide se publica.
        inicio = f"Agradecemos a avaliação, {n}." if n else "Agradecemos a avaliação."
        return Rascunho(
            f"{inicio} Se quiser contar mais sobre a sua experiência, a gerência da unidade está à disposição.",
            self.nome,
        )


ESQUEMA_SAIDA = {
    "type": "object",
    "properties": {
        "categoria": {"type": "string", "enum": [
            "elogio_limpo", "positiva_com_ressalva", "ambigua", "negativa_comum",
            "negativa_sensivel", "negativa_sem_texto"]},
        "resposta": {"type": "string"},
    },
    "required": ["categoria", "resposta"],
    "additionalProperties": False,
}


class ProvedorClaude:
    """
    Rascunho pela Claude API. Também devolve a categoria na opinião da IA: o
    pipeline fica com a MAIS conservadora entre regra e IA, nunca a mais otimista.
    """

    nome = "claude"
    MODELO = "claude-sonnet-5-5"

    def __init__(self, guia: GuiaVoz = GUIA_PADRAO, modelo: str | None = None):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("defina ANTHROPIC_API_KEY no ambiente para usar o provedor claude")
        try:
            import anthropic  # dependência opcional
        except ImportError as e:
            raise RuntimeError("instale o pacote opcional: pip install anthropic") from e
        self._anthropic = anthropic
        self.cliente = anthropic.Anthropic()  # lê a chave do ambiente
        self.guia = guia
        self.modelo = modelo or self.MODELO

    def _sistema(self) -> str:
        regras = "\n".join(f"- {r}" for r in self.guia.regras_texto)
        return (
            f"Você redige respostas públicas a avaliações de clientes de {self.guia.marca}, "
            "um restaurante com várias unidades.\n"
            "Primeiro classifique a avaliação numa categoria; depois escreva a resposta.\n"
            "Categorias: elogio_limpo (elogio sem nenhuma crítica), positiva_com_ressalva "
            "(elogio com crítica embutida), ambigua (nota e texto não combinam, sarcasmo, spam), "
            "negativa_comum, negativa_sensivel (saúde, higiene, cobrança, entrega não recebida, "
            "discriminação, conduta grave, menção jurídica), negativa_sem_texto.\n"
            "Na dúvida entre duas categorias, escolha a mais cautelosa.\n"
            f"Regras de escrita:\n{regras}\n"
            "Se a categoria for negativa_sensivel ou negativa_sem_texto, devolva resposta vazia."
        )

    def rascunhar(self, r: Review, c: Classificacao) -> Rascunho | None:
        entrada = {
            "nota": r.nota,
            "texto": r.texto,
            "primeiro_nome_do_cliente": primeiro_nome(r.cliente),
        }
        try:
            resp = self.cliente.beta.messages.create(
                model=self.modelo,
                max_tokens=1024,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                output_config={"effort": "low",
                               "format": {"type": "json_schema", "schema": ESQUEMA_SAIDA}},
                system=self._sistema(),
                messages=[{"role": "user", "content": json.dumps(entrada, ensure_ascii=False)}],
            )
            if resp.stop_reason != "end_turn":
                return None
            texto = "".join(b.text for b in resp.content if b.type == "text")
            dados = json.loads(texto)
            return Rascunho(dados.get("resposta", "").strip(), self.nome, dados.get("categoria"))
        except Exception:  # falha segura: qualquer erro vira "pessoa decide"
            return None


def criar_provedor(nome: str):
    if nome == "regras":
        return ProvedorRegras()
    if nome == "claude":
        return ProvedorClaude()
    raise ValueError(f"provedor desconhecido: {nome}")
