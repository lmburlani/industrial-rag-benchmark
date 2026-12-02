import argparse
import re
from db import query
from llm import generate, MODEL
from retrieval import get_retriever

SCHEMA = """
sensor_readings(timestamp, machine_id, machine_type, factory, temperature, pressure, vibration, energy_kwh, is_anomaly)
maintenance_events(event_id, machine_id, event_date, event_type, description, severity)
machine_type: pump | compressor | conveyor. event_type: inspection_required | routine_check. severity: high | medium | low.
"""


def safe_select(sql):
    sql = re.sub(r"```(?:sql)?", "", sql).strip().rstrip(";").strip()
    if not sql.lower().startswith(("select", "with")):
        raise ValueError("A consulta gerada não é um SELECT.")
    if ";" in sql:
        raise ValueError("Apenas uma consulta por vez é permitida.")
    return sql


def sql_prompt(question):
    return f"""Write one DuckDB SELECT query that answers the question. Return only the SQL, no markdown.
If the question is about machines, put machine_id as the first column.

Tables:
{SCHEMA}
Question: {question}"""


def answer_prompt(question, evidence):
    return f"""Answer in Portuguese using only the evidence below. If it is not enough, say so. Do not invent numbers.

Question: {question}

Evidence:
{evidence}"""


def ask(question, mode="hybrid", model=MODEL, method="embeddings"):
    """mode: 'sql' (só consulta), 'rag' (só busca por semelhança) ou 'hybrid' (os dois)."""
    docs = get_retriever(method).search(question) if mode in ("rag", "hybrid") else []

    sql, result = None, None
    if mode in ("sql", "hybrid"):
        sql = safe_select(generate(sql_prompt(question), model))
        result = query(sql)

    parts = []
    if result is not None:
        parts.append("Resultado da consulta SQL:\n" + result.head(30).to_string(index=False))
    if docs:
        parts.append("Textos recuperados:\n" + "\n".join(d["text"] for d in docs))

    answer = generate(answer_prompt(question, "\n\n".join(parts)), model)
    return {"docs": docs, "sql": sql, "result": result, "answer": answer}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--mode", choices=["sql", "rag", "hybrid"], default="hybrid")
    parser.add_argument("--method", choices=["embeddings", "tfidf"], default="embeddings")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()

    out = ask(args.question, args.mode, args.model, args.method)
    for doc in out["docs"]:
        print(f"[doc] {doc['id']} ({doc['score']:.2f})")
    if out["sql"]:
        print(f"[sql] {out['sql']}")
        print(out["result"].head(30).to_string(index=False))
    print(f"\n{out['answer']}")


if __name__ == "__main__":
    main()
