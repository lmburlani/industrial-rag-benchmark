import argparse
import re
import time
from pathlib import Path
import numpy as np
import pandas as pd
from ask import ask
from cases import CASES
from db import query
from llm import MODEL, generate
from retrieval import get_retriever

REPORTS = Path(__file__).resolve().parents[1] / "reports"
MODES = ("sql", "rag", "hybrid")


def first_col(df):
    return set(df.iloc[:, 0].astype(str))


def machine_ids(text, valid):
    text = re.sub(r"\d+[.,]\d+", " ", text)                        # decimais não são IDs
    text = re.sub(r"\b\d+\s+máquinas?\b", " ", text)               # "3 máquinas" é contagem, não ID
    return {n for n in re.findall(r"\d+", text) if n in valid}


def answer_ok(case, answer, gold, valid):
    text = answer.lower()
    if gold is not None and machine_ids(text, valid) != first_col(gold):  # faltou ou sobrou máquina
        return False
    keywords = case.get("keywords", [])
    return sum(k in text for k in keywords) >= min(2, len(keywords))


def evaluate_retrieval(methods=("embeddings", "tfidf")):
    rows = []
    for method in methods:
        retriever = get_retriever(method)
        for category in ("conceitual", "mista", "numérica"):
            ranks, machines = [], []
            for case in (c for c in CASES if c["category"] == category):
                found = [d["id"] for d in retriever.search(case["question"], k=len(retriever.docs))]
                if "doc" in case:
                    ranks.append(found.index(case["doc"]) + 1)
                if "gold_sql" in case:
                    expected = {f"summary_machine_{m}" for m in first_col(query(case["gold_sql"]))}
                    machines.append(len(expected & set(found[:3])) / min(3, len(expected)))
            ranks = np.array(ranks)
            rows.append({"método": method, "categoria": category,
                         "texto certo em 1º": round((ranks == 1).mean(), 2) if len(ranks) else "-",
                         "texto certo no top-3": round((ranks <= 3).mean(), 2) if len(ranks) else "-",
                         "máquinas certas no top-3": round(np.mean(machines), 2) if machines else "-"})
    return pd.DataFrame(rows)


def evaluate_end_to_end(model, method):
    valid = first_col(query("SELECT DISTINCT machine_id FROM sensor_readings"))
    generate("Responda apenas: ok", model)  # falha logo se o Ollama não estiver pronto
    rows = []
    for case in CASES:
        gold = query(case["gold_sql"]) if "gold_sql" in case else None
        if gold is not None:
            assert not gold.empty, f"gabarito vazio: {case['question']}"
        for mode in MODES:
            sql_ok = np.nan if gold is None or mode == "rag" else 0.0
            start = time.perf_counter()
            try:
                out = ask(case["question"], mode, model, method)
                if not np.isnan(sql_ok):
                    sql_ok = float(first_col(out["result"]) == first_col(gold))
                ok, error = answer_ok(case, out["answer"], gold, valid), ""
            except Exception as e:
                ok, error = False, f"{type(e).__name__}: {str(e)[:80]}"
            rows.append({"category": case["category"], "question": case["question"], "mode": mode,
                         "sql_ok": sql_ok, "answer_ok": float(ok),
                         "seconds": round(time.perf_counter() - start, 1), "error": error})
    return pd.DataFrame(rows)


def md(df):
    cols = [df.index.name or ""] + list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [str(v) for v in row]) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true", help="roda também a avaliação ponta a ponta (precisa do Ollama)")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--method", choices=["embeddings", "tfidf"], default="embeddings",
                        help="busca usada na avaliação ponta a ponta")
    args = parser.parse_args()

    REPORTS.mkdir(exist_ok=True)
    sections = ["## Busca (sem LLM)", md(evaluate_retrieval().set_index("método"))]

    if args.llm:
        df = evaluate_end_to_end(args.model, args.method)
        df.to_csv(REPORTS / "evaluation.csv", index=False)
        acc = df.pivot_table(index="category", columns="mode", values="answer_ok").round(2)
        sql = df.pivot_table(index="category", columns="mode", values="sql_ok").dropna(how="all").round(2)
        sec = df.groupby("mode")["seconds"].mean().round(1).to_frame("segundos (média)")
        sections += ["## Resposta correta por categoria", md(acc),
                     "## SQL correto (execution accuracy)", md(sql),
                     "## Latência", md(sec),
                     f"Execuções com erro: {(df['error'] != '').sum()} de {len(df)}"]

    text = "\n\n".join(sections)
    (REPORTS / "results.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
