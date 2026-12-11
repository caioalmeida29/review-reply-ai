"""Tipos do motor: avaliação normalizada, classificação, rascunho e item da fila."""

from __future__ import annotations

from dataclasses import dataclass, field

# Fontes conhecidas. Só as que têm API de resposta podem publicar sozinhas.
GOOGLE = "google"
DELIVERY = "delivery"

# Categorias da triagem (o que a avaliação É).
ELOGIO_LIMPO = "elogio_limpo"
POSITIVA_COM_RESSALVA = "positiva_com_ressalva"
AMBIGUA = "ambigua"
NEGATIVA_COMUM = "negativa_comum"
NEGATIVA_SENSIVEL = "negativa_sensivel"
NEGATIVA_SEM_TEXTO = "negativa_sem_texto"

# Decisões (o que fazemos com ela).
PUBLICAR_AUTO = "publicar_auto"   # sai sozinha
APROVACAO = "aprovacao"           # rascunho pronto, pessoa aprova antes
SO_PESSOA = "so_pessoa"           # tema sensível: pessoa escreve, IA não rascunha
SEM_RESPOSTA = "sem_resposta"     # registra, não responde (ex.: só estrela, histórico)

DECISOES = (PUBLICAR_AUTO, APROVACAO, SO_PESSOA, SEM_RESPOSTA)

# Ordem de cautela: quanto maior, mais conservadora a decisão.
CAUTELA = {PUBLICAR_AUTO: 0, APROVACAO: 1, SO_PESSOA: 2, SEM_RESPOSTA: 1}


@dataclass(frozen=True)
class Loja:
    loja_id: str
    nome: str
    google_location: str
    delivery_merchant: str
    canal_loja: str          # ID do canal da loja (nunca o nome)


@dataclass(frozen=True)
class Review:
    fonte: str
    id_origem: str           # vazio quando a fonte não dá ID estável
    loja_id: str             # "" quando a loja não foi reconhecida
    nota: int
    texto: str
    cliente: str
    criado_em: str           # ISO 8601
    ja_respondida: bool = False


@dataclass(frozen=True)
class Classificacao:
    sentimento: str          # positiva | neutra | negativa
    categoria: str
    temas: tuple = ()
    motivo: str = ""


@dataclass(frozen=True)
class Rascunho:
    texto: str
    origem: str              # "regras" | "claude"
    categoria_ia: str | None = None   # opinião da IA sobre a categoria, se houver


@dataclass
class ItemFila:
    review: Review
    impressao: str
    classificacao: Classificacao
    decisao: str
    motivo: str
    rascunho: Rascunho | None = None
    problemas_voz: list = field(default_factory=list)
    canais: list = field(default_factory=list)
