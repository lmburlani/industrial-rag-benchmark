# Industrial RAG Benchmark

Projeto de estudo para investigar como diferentes abordagens respondem a perguntas sobre dados industriais numéricos

A base utiliza dados simulados de sensores de 12 máquinas e eventos de manutenção. Com esses dados, o projeto compara três abordagens:

- **SQL + LLM:** utiliza o modelo para interpretar a pergunta e gerar uma consulta SQL
- **Vector RAG:** busca informações relacionadas à pergunta em uma base de conhecimento
- **Hybrid RAG:** combina a busca por contexto com consultas SQL para unir informações e resultados numéricos

## Objetivo

Avaliar se a busca vetorial realmente agrega valor quando a maior parte dos dados é numérica, e identificar em quais tipos de pergunta cada abordagem funciona melhor

## Avaliação

Os testes incluem perguntas numéricas, conceituais e perguntas que exigem os dois tipos de informação. São avaliados a recuperação do contexto esperado, a correção dos resultados e o tempo de resposta

## Observação

Este é um experimento de estudo. Os dados são fictícios e foram criados para permitir testes controlados. Os resultados servem como uma comparação inicial entre as abordagens, não como conclusão definitiva sobre o uso de RAG em ambientes industriais reais

Referência relacionada: [TableRAG](https://aclanthology.org/anthology-files/pdf/stil/2024.stil-1.pdf)
