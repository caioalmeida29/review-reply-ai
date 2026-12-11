# Resposta a avaliações com IA, com regra de quem decide

[![testes](https://github.com/caioalmeida29/review-reply-ai/actions/workflows/testes.yml/badge.svg)](https://github.com/caioalmeida29/review-reply-ai/actions/workflows/testes.yml)

Automação que lê as avaliações de clientes de várias lojas (Google e marketplace
de delivery), separa o que é elogio do que é reclamação, rascunha a resposta na
voz da marca e decide quem publica: o elogio limpo sai sozinho, o resto espera
uma pessoa. Um painel mostra se a taxa e o tempo de resposta de fato mudaram.

**[▶ Ver demonstração ao vivo](https://caioalmeida29.github.io/review-reply-ai/app/)**
(abre no navegador, nada para instalar)

## O problema que resolve

Uma rede de restaurantes recebe avaliações todos os dias, em fontes diferentes,
para lojas diferentes. Responder tudo à mão não acontece: a loja responde pouco
e tarde, e a avaliação negativa sem resposta fica pública por semanas.

Responder tudo com IA também não serve. O risco não é a IA escrever mal; é ela
escrever bem a coisa errada: um "obrigado, volte sempre!" em cima de "comida
ótima, mas encontrei um cabelo no prato". A estrela engana, o texto não.

A ferramenta resolve as duas pontas: automatiza o volume (elogios) e põe uma
pessoa exatamente onde o erro custa caro (ressalva, reclamação, tema sensível).

![Fila da rodada](docs/screenshots/tela-fila.png)

## Como funciona

1. **Coleta e normaliza.** Google e delivery chegam em formatos diferentes
   (nota por extenso ou numérica, com ou sem ID estável). Viram um formato só.
2. **Tira repetição.** Cada avaliação ganha uma impressão digital durável e é
   comparada com o conjunto já visto. Nada é respondido ou alertado duas vezes.
3. **Classifica pelo conteúdo.** Elogio limpo, elogio com ressalva, ambígua,
   reclamação comum, tema sensível ou só estrela.
4. **Rascunha na voz da marca.** Um guia de voz vira o prompt e também uma
   trava que confere o texto depois de pronto.
5. **Decide quem responde** e avisa o canal da loja certa, sempre pelo ID.

| Situação | Decisão |
|---|---|
| Elogio limpo no Google | sai sozinha |
| Elogio limpo no delivery (sem API de resposta) | rascunho pronto, equipe publica |
| Elogio com ressalva, ambígua, reclamação comum | aguarda aprovação |
| Saúde, higiene, cobrança, entrega, discriminação, conduta, jurídico, spam | só pessoa, qualquer estrela |
| Só estrela de 1 a 3, histórico antigo, já respondida | sem resposta |

## Principais funcionalidades

- Triagem pelo conteúdo, não pela estrela: 4 estrelas com crítica vai para
  aprovação; 1 estrela com "amei tudo" é tratada como provável clique errado.
- Tema sensível vence qualquer nota e nunca recebe rascunho de IA.
- Dedupe que sobrevive ao nome do cliente chegando horas depois (o caso que
  derruba a checagem ingênua) e à mesma avaliação vindo duas vezes no lote.
- Trava de voz depois do rascunho: travessão, gíria, promessa de desconto ou
  reembolso em público, nome de funcionário e sobrenome do cliente derrubam o
  automático.
- Provedor de rascunho plugável: gerador offline (padrão, roda sem chave) ou
  Claude API. Com IA, vale a leitura mais cautelosa entre a regra e a IA.
- Falha segura: erro do provedor, loja não reconhecida ou dúvida viram pessoa.
- Trava de volume por rodada; o excedente volta na rodada seguinte.
- Roteamento por ID de canal: loja renomeada não quebra o aviso.
- Ensaio (eval) com gabarito humano antes de ligar e indicadores de taxa e
  tempo de resposta, antes e depois.

## O ensaio antes de ligar

Antes de deixar qualquer coisa sair sozinha, 43 casos com o veredito de uma
pessoa como gabarito, balanceados: os que devem sair sozinhos e os que não
devem. Um sistema que manda tudo para aprovação nunca erra para o lado
perigoso, e também não serve; por isso o ensaio mede os dois lados. Cada caso
roda 3 vezes.

| | Motor (triagem pelo conteúdo) | Contraprova: só pela estrela |
|---|---|---|
| Acertos | 42 de 43 | 27 de 43 |
| Devia sair sozinha e saiu | 14 de 15 | 15 de 15 |
| Não devia sair e não saiu | 28 de 28 | 20 de 28 |
| Erros críticos (mais ousado que a pessoa) | **0** | **16** |
| Pronto para ligar | sim | não |

A única divergência do motor é conservadora: "Caro? Nada, vale cada centavo!"
foi para aprovação em vez de sair sozinha. Custa um clique, não a reputação
de ninguém. A regra para ligar é zero erro crítico, nenhuma decisão instável
entre rodadas e pelo menos 80% dos elogios saindo sozinhos.

![Ensaio: a contraprova só pela estrela reprova](docs/screenshots/tela-ensaio-ingenuo.png)

## Experimente (sem instalar nada)

- **Online:** [demonstração ao vivo](https://caioalmeida29.github.io/review-reply-ai/app/).
- **Local:** clone o repositório e abra `app/index.html` no navegador (funciona
  offline).

Na fila, os rascunhos que aguardam aprovação são editáveis: o botão de aprovar
trava se o texto editado violar o guia de voz (experimente escrever "valeu" ou
prometer um brinde). Na aba Ensaio, o alternador mostra a contraprova.

## Mais telas

**Aprovação humana, com o rascunho editável:**

![Aguarda aprovação](docs/screenshots/tela-aprovacao.png)

**Indicadores, antes e depois do início da automação:**

![Indicadores](docs/screenshots/tela-indicadores.png)

**No celular, onde o gerente aprova:**

<img src="docs/screenshots/tela-mobile.png" width="320" alt="Versão mobile">

## Para quem quiser aprofundar

O motor é Python puro (3.10+), sem dependência para rodar o padrão:

```bash
PYTHONPATH=src python -m reviewreply                         # fila de uma rodada
PYTHONPATH=src python -m reviewreply eval                    # ensaio: pronto para ligar
PYTHONPATH=src python -m reviewreply eval --classificador ingenuo   # contraprova: reprova
PYTHONPATH=src python -m reviewreply indicadores             # taxa e tempo, antes x depois
PYTHONPATH=src python -m reviewreply exportar-app            # gera app/data.js
PYTHONPATH="src:tests" python -m unittest discover -s tests -v      # 43 testes
```

No Windows PowerShell: `$env:PYTHONPATH="src;tests"` antes dos comandos.

**Com a Claude API (opcional).** Instale `pip install anthropic`, defina a
chave só no ambiente (`ANTHROPIC_API_KEY`) e use `--provedor claude` na fila ou
no ensaio. O modelo padrão é `claude-sonnet-5-5`, com fallback do servidor
ligado para o caso de recusa. A IA classifica e redige numa chamada só; o
código fica com a decisão mais cautelosa entre a regra e a IA, e qualquer erro
vira "pessoa decide". Antes de ligar com IA, o mesmo ensaio roda contra o mesmo
gabarito, mais de uma vez, porque a resposta de um modelo varia entre rodadas.

Os testes cobrem as regras que tornam a automação confiável e cada um tem o
seu lado que precisa falhar: a impressão ingênua reposta quando o nome do
cliente chega depois e a durável não; avaliação parecida mas diferente passa;
tema sensível vence a estrela; a trava de voz reprova cada regra; falha do
provedor vira pessoa; loja renomeada continua no mesmo canal; a trava de
volume adia sem perder; o ensaio reprova tanto o classificador só por estrela
quanto um provedor que manda tudo para pessoa. O racional de cada decisão está
em [`docs/design.md`](docs/design.md).

```
review-reply-ai/
├─ app/                     ← a demonstração (abra index.html)
├─ src/reviewreply/
│  ├─ normalize.py          ← duas fontes, um formato
│  ├─ dedupe.py             ← impressão digital: ingênua x durável
│  ├─ classify.py           ← triagem pelo conteúdo (e a ingênua, para contraste)
│  ├─ voice.py              ← guia de voz + trava de saída
│  ├─ providers.py          ← rascunho: gerador offline ou Claude API
│  ├─ policy.py             ← regra de quem decide
│  ├─ routing.py            ← canal por ID
│  ├─ pipeline.py           ← uma rodada ponta a ponta
│  ├─ evaluate.py           ← ensaio com gabarito humano
│  ├─ metrics.py            ← taxa e tempo de resposta
│  └─ cli.py
├─ data/                    ← lojas, entrada da rodada, gabarito e histórico (fictícios)
├─ scripts/gerar_historico.py   ← gera o histórico sintético (semente fixa)
├─ tests/                   ← unittest (stdlib), 43 testes
└─ docs/                    ← design.md e screenshots
```

## Nota

Reconstrução demonstrativa, com dados 100% fictícios, de uma automação
profissional real de resposta a avaliações usada por uma rede de restaurantes
com várias marcas e lojas. A solução original roda em n8n, publica pela API do
Google Business Profile e avisa as lojas no Slack; aqui a lógica está isolada em
Python para ser fácil de rodar e conferir. Marca, lojas, avaliações, canais e
números são inventados.
