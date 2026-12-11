# Desenho: onde mora o cuidado

## O ponto de partida

Responder avaliação é trabalho que todo mundo concorda que importa e quase
ninguém faz em dia. A loja responde pouco, tarde e de jeitos diferentes. O
primeiro impulso é "deixa a IA responder tudo". O problema é que o erro de uma
resposta automática é público, fica lá e é lido por quem ainda não visitou a
loja. Uma resposta alegre em cima de uma reclamação é pior que nenhuma.

O desenho parte de uma pergunta simples: **em que casos uma resposta errada é
barata, e em quais é cara?** Elogio limpo: barata, então automatiza. Ressalva,
reclamação, tema sensível: cara, então uma pessoa fica no caminho.

## As decisões de regra

**Triagem pelo conteúdo, não pela estrela.** A nota diz pouco. Quatro estrelas
com "mas demorou 50 minutos" é elogio com ressalva; cinco estrelas com "passei
mal depois" é tema de saúde; uma estrela com "amei tudo" é clique errado. A
categoria sai do texto, e a estrela só desempata.

**Tema sensível vence qualquer estrela e não recebe rascunho de IA.** Saúde,
higiene, cobrança, entrega não recebida, discriminação, conduta grave, menção
jurídica e spam vão direto para uma pessoa. Nesses casos o que resolve não é
um texto bem escrito, é alguém da loja agir. Um rascunho pronto incentiva
publicar sem agir.

**Na dúvida, a leitura mais cautelosa.** Com o provedor de IA ligado, a IA
também dá a categoria dela. Se regra e IA discordam, vale a mais cautelosa,
nunca a mais otimista. Se o provedor falha (rede, formato inválido, recusa),
o caso vai para pessoa. Falha nunca vira publicação.

**A política mora no código, não no prompt.** A IA escreve; a regra de quem
publica é um arquivo legível (`policy.py`), testado e revisável. Trocar de
modelo ou de prompt não muda o que pode sair sozinho.

**Trava de voz depois do rascunho.** O guia de voz entra no prompt, mas prompt
é pedido, não garantia. Depois do texto pronto, uma checagem em código barra
travessão, gíria, promessa de desconto ou reembolso em público, marcador de
modelo esquecido, sobrenome do cliente e nome de funcionário citado pelo
cliente (a voz é da marca; o elogio ao funcionário é repassado internamente).
Texto reprovado não é descartado: desce para aprovação com o problema apontado.

**Fonte sem API de resposta não publica sozinha.** O marketplace de delivery
não aceita resposta por API. Em vez de esconder isso, o motor deixa o rascunho
pronto e marca "a equipe cola no portal".

**Histórico não é respondido.** Só avaliações depois do início da automação
entram. Responder em massa avaliações de meses atrás parece robô (e é).

**Trava de volume.** No máximo N publicações automáticas por rodada. Se algo
der errado, o estrago tem teto. O excedente não é perdido: não entra no
conjunto de vistas e volta na rodada seguinte.

## Dedupe: a impressão digital que não muda

A primeira versão de qualquer dedupe compara "tudo": loja, data, nota, cliente
e texto. Funciona no teste e falha na vida real, porque um campo muda depois
da primeira leitura: no marketplace, o nome do cliente chega vazio e é
preenchido horas depois. A mesma avaliação ganha impressão nova e é tratada
como inédita: alerta repetido no canal da loja.

A impressão durável usa o ID da fonte quando ele existe e é estável (Google).
Sem ID, usa só o que não muda depois de publicado: loja, data, nota e texto
normalizado (espaço e caixa não contam). O cliente fica de fora de propósito.
As duas versões convivem em `dedupe.py` para o contraste ficar testável.

Duas escolhas a mais: comparar por **pertencimento ao conjunto** já visto (e
não por "data da última rodada"), para sobreviver a reinício e atraso da
fonte; e marcar como vista **só depois de tratar**, para uma falha no meio do
caminho não esconder a avaliação para sempre.

## Roteamento por ID, nunca por nome

Canal de loja muda de nome (loja renomeada, canal unificado, acento
acrescentado). Postar pelo nome quebra em silêncio no dia da mudança, e se a
falha de envio impedir o registro da avaliação como vista, ela volta a cada
rodada. O motor sempre roteia pelo ID do canal. Loja não reconhecida não some:
vai para o canal central. Negativa vai também ao canal central de negativas.

## O ensaio antes de ligar

Nenhuma automação que decide algo caro (publicar em nome da marca) liga sem
prova. A prova aqui é um gabarito com o veredito de uma pessoa, em casos
balanceados, rodados mais de uma vez:

- **Os dois lados.** Mede "não devia sair e não saiu" (segurança) e "devia sair
  e saiu" (utilidade). Um sistema que segura tudo tira nota máxima no primeiro
  e zero no segundo, e o ensaio reprova.
- **Erros não pesam igual.** Erro crítico é o sistema ser mais ousado que a
  pessoa; tem que ser zero. Erro conservador é ser mais cauteloso; custa
  trabalho, não reputação.
- **Mais de uma rodada.** Com IA, a mesma entrada pode dar decisões diferentes.
  Para o ensaio, vale a decisão mais ousada entre as rodadas, e decisão
  instável reprova.
- **Contraprova.** O mesmo ensaio roda com uma triagem só pela estrela. Ela
  precisa reprovar (16 erros críticos), senão o ensaio não prova nada.

## Indicadores

A pergunta que justifica a ferramenta é "a taxa de resposta subiu e o tempo
caiu?". O painel compara antes e depois do início da automação, por loja e na
rede, e separa as negativas, que são onde a falta de resposta mais pesa. O
tempo é mediano, não médio: uma resposta dada três semanas depois não deve
esconder que o normal virou "no mesmo dia". Período sem dado aparece como
"n/d", nunca como zero.
