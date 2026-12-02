# Industrial RAG Benchmark

Estudo de caso: **a IA acerta quando a pergunta é sobre números?**

LLMs escrevem textos muito bem, mas têm baixa performance com dados numéricos e costumam errar médias, rankings e somas, este estudo de caso avalia o desempenho das respostas quando esses números são apresentados como texto.

## Proposta

Dados fictícios de 12 máquinas industriais (bombas, compressores e esteiras): seis meses de leituras de temperatura, pressão, vibração e energia, mais um histórico de manutenção. Cinco máquinas têm um período de falha. Há também um pequeno manual com 11 textos explicando o que cada medida significa.

## As três abordagens

| Abordagem | O que faz | Analogia |
|---|---|---|
| **SQL + LLM** | A IA escreve uma consulta e o banco calcula a resposta | Usar uma planilha |
| **Vector RAG** | Busca os textos mais parecidos com a pergunta (manual e um resumo de cada máquina) e a IA responde com eles | Folhear um manual e ler algumas páginas |
| **Hybrid RAG** | O banco calcula e a busca traz o contexto | Planilha e manual juntos |

RAG é quando a IA responde consultando textos buscados por semelhança com a pergunta.

## Como foi testado

19 perguntas de três tipos:

- **Numéricas (6):** "Quais são as 3 máquinas com maior vibração média?"
- **Conceituais (8):** "O que pode indicar um aumento sustentado de vibração?"
- **Mistas (5):** "Qual máquina tem a maior vibração média e o que isso pode indicar?"

Cada pergunta numérica tem um gabarito calculado direto no banco. Uma resposta só conta como correta se citar exatamente as máquinas certas, sem faltar nem sobrar nenhuma. Nas conceituais, ela precisa citar os termos esperados do manual.

Nesta etapa, foi avaliada a busca: o texto certo aparece em primeiro lugar? As máquinas certas aparecem entre os 3 textos recuperados?

## Resultados

Busca por palavras em comum (a versão mais simples de busca), sobre 23 textos (11 do manual e 12 resumos de máquinas):

| Tipo de pergunta | Texto certo em 1º lugar | Máquinas certas entre os 3 textos recuperados |
|---|---|---|
| Conceitual | 88% | – |
| Mista | 60% | 0% |
| Numérica | – | 6% |

Cada coluna só mede o que se aplica: perguntas conceituais não têm máquina como resposta, e perguntas numéricas não têm um texto do manual esperado.

## Conclusão

- **Para calcular, a busca por palavras não serviu.** Ela compara palavras, não valores, então não sabe qual máquina tem a maior média. Nas perguntas numéricas, só 6% das máquinas certas apareceram entre os textos recuperados. Ranking, soma e média são trabalho para o SQL.
- **Para explicar, a busca funciona.** Nas perguntas conceituais, o texto certo foi o primeiro em 88% dos casos.
- **Pergunta mista confunde a busca.** A parte numérica ("3 máquinas com maior temperatura média") puxa a busca para o lado errado: o texto certo ficou em 1º lugar em 60% dos casos, e numa das perguntas apareceu só na 21ª posição de 23.
- **Leitura do estudo:** a divisão natural é SQL para os números e busca para o contexto. O híbrido só deve compensar se a busca receber apenas a parte conceitual da pergunta, o que fica como próximo teste.

## Limites

- Foi medida apenas a busca por palavras. A busca por significado (embeddings) e as respostas do modelo (acerto, SQL e tempo) ficam para a próxima etapa.
- São 19 perguntas, uma execução e um modelo pequeno (llama3.2).
- Os dados são fictícios e as falhas foram injetadas de propósito, então são mais fáceis de achar do que numa fábrica real. É uma comparação inicial, não uma conclusão sobre RAG em ambiente industrial.

Referência relacionada: [TableRAG](https://aclanthology.org/anthology-files/pdf/stil/2024.stil-1.pdf)