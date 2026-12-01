# Industrial RAG Benchmark

Pequeno experimento que compara três formas de responder perguntas sobre dados industriais simulados (sensores de 12 máquinas + eventos de manutenção):

- **SQL + LLM:** o LLM gera uma consulta SQL, executada no DuckDB.
- **Vector RAG:** busca por similaridade numa base de conhecimento (definições, causas de falha, regras) e o LLM responde com o texto recuperado.
- **Hybrid RAG:** a busca vetorial entra como contexto do SQL e da resposta final.

A pergunta: a busca vetorial agrega valor quando os dados são principalmente numéricos?

## Como rodar

```bash
pip install -r requirements.txt
python src/generate_data.py          # cria data/industrial.duckdb
pytest                               # testes (não precisam de LLM)
python src/evaluate.py               # retrieval: embeddings vs TF-IDF
```

Para as perguntas com LLM, instale o [Ollama](https://ollama.com) e baixe o modelo:

```bash
ollama pull llama3.2
python src/ask.py "Qual máquina tem a maior vibração média e o que isso pode indicar?" --mode hybrid
python src/evaluate.py --llm         # avaliação ponta a ponta
```

O primeiro uso de embeddings baixa o modelo `paraphrase-multilingual-MiniLM-L12-v2` (~470 MB).

## Avaliação

15 perguntas em português, 5 por categoria:

| Categoria | Exemplo | Quem deveria responder |
|---|---|---|
| numérica | Quais são as 3 máquinas com maior vibração média? | SQL |
| conceitual | O que pode indicar um aumento sustentado de vibração? | Vector RAG |
| mista | Qual máquina tem a maior vibração média e o que isso pode indicar? | Hybrid |

Métricas:

- **Retrieval:** hit@1, hit@3 e MRR do documento esperado, com TF-IDF como baseline.
- **SQL correto:** o resultado da consulta gerada tem os mesmos `machine_id` do SQL de gabarito.
- **Resposta correta:** a resposta cita os ids do gabarito e/ou uma palavra-chave do documento esperado.
- **Latência:** tempo médio por pergunta.

## Resultados

Rode `python src/evaluate.py --llm` e cole aqui as tabelas geradas em `reports/results.md`.

## Limitações

- Dados sintéticos e base de conhecimento com 11 documentos: com `top_k=3`, o acaso já acerta ~27%.
- A checagem da resposta é por texto (ids e palavras-chave), não por julgamento semântico.
- Resultados dependem do LLM local (`llama3.2`, 3B); modelos maiores devem gerar SQL melhor.
- 15 perguntas dão uma indicação, não significância estatística.

## Estrutura

```
src/generate_data.py   gera o banco DuckDB
src/db.py              consulta somente leitura, sem acesso a arquivos
src/retrieval.py       busca vetorial (embeddings) e baseline TF-IDF
src/llm.py             chamada ao Ollama
src/ask.py             as três abordagens + CLI
src/evaluate.py        perguntas, gabaritos e métricas
data/knowledge.json    base de conhecimento
tests/                 testes
```

Referência conceitual: [TableRAG](https://aclanthology.org/anthology-files/pdf/stil/2024.stil-1.pdf).
