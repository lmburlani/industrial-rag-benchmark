import argparse
import re
import time
from pathlib import Path
import numpy as np
import pandas as pd
from ask import ask
from db import query
from llm import MODEL
from retrieval import get_retriever

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def top(expr, n):
    return f"SELECT machine_id FROM sensor_readings GROUP BY machine_id ORDER BY {expr} DESC LIMIT {n}"


ANOMALOUS = "SELECT DISTINCT machine_id FROM sensor_readings WHERE is_anomaly"

# gold_sql: gabarito numérico | doc: documento que deveria ser recuperado
# keywords: a resposta precisa citar ao menos uma
CASES = [
    # numéricas: só o SQL responde
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior vibração média?",
     "gold_sql": top("AVG(vibration)", 3)},
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior temperatura média?",
     "gold_sql": top("AVG(temperature)", 3)},
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior consumo total de energia?",
     "gold_sql": top("SUM(energy_kwh)", 3)},
    {"category": "numérica", "question": "Quais máquinas tiveram leituras anômalas?",
     "gold_sql": ANOMALOUS},
    {"category": "numérica", "question": "Quais máquinas tiveram evento de inspeção com severidade alta?",
     "gold_sql": "SELECT machine_id FROM maintenance_events WHERE event_type = 'inspection_required' AND severity = 'high'"},
    # conceituais: só a base de conhecimento responde
    {"category": "conceitual", "question": "O que pode indicar um aumento sustentado de vibração?",
     "doc": "metric_vibration", "keywords": ["rolamento", "desbalanceamento", "folga"]},
    {"category": "conceitual", "question": "O que significa pressão fora da faixa normal?",
     "doc": "metric_pressure", "keywords": ["vazamento", "bloqueio", "controle"]},
    {"category": "conceitual", "question": "Como interpretar um aumento no consumo de energia?",
     "doc": "metric_energy", "keywords": ["carga", "eficiência"]},
    {"category": "conceitual", "question": "Como o rótulo de anomalia é definido neste dataset?",
     "doc": "anomaly_definition", "keywords": ["simulad", "gerad", "linha de base"]},
    {"category": "conceitual", "question": "Quais são as falhas típicas de bombas?",
     "doc": "machine_pump", "keywords": ["cavitação", "vedação", "desalinhamento"]},
    # mistas: precisam dos dois
    {"category": "mista", "question": "Qual máquina tem a maior vibração média e o que isso pode indicar?",
     "gold_sql": top("AVG(vibration)", 1), "doc": "metric_vibration",
     "keywords": ["rolamento", "desbalanceamento", "folga"]},
    {"category": "mista", "question": "Quais são as 3 máquinas com maior temperatura média e qual a causa possível?",
     "gold_sql": top("AVG(temperature)", 3), "doc": "metric_temperature",
     "keywords": ["atrito", "refrigeração", "sobrecarga"]},
    {"category": "mista", "question": "Quais máquinas tiveram leituras anômalas e o que o rótulo de anomalia significa?",
     "gold_sql": ANOMALOUS, "doc": "anomaly_definition", "keywords": ["simulad", "gerad", "linha de base"]},
    {"category": "mista", "question": "Qual máquina consome mais energia no total e como interpretar consumo alto?",
     "gold_sql": top("SUM(energy_kwh)", 1), "doc": "metric_energy", "keywords": ["carga", "eficiência"]},
    {"category": "mista", "question": "Qual máquina tem a maior pressão média e o que pressão fora da faixa pode indicar?",
     "gold_sql": top("AVG(pressure)", 1), "doc": "metric_pressure", "keywords": ["vazamento", "bloqueio", "controle"]},
]


def first_col(df):
    return set(df.iloc[:, 0].astype(str))


def answer_ok(case, answer, gold):
    text = answer.lower()
    if gold is not None and not all(re.search(rf"\b{re.escape(v.lower())}\b", text) for v in first_col(gold)):
        return False
    return not case.get("keywords") or any(k in text for k in case["keywords"])


def evaluate_retrieval():
    rows = []
    for method in ("embeddings", "tfidf"):
        retriever = get_retriever(method)
        ranks = []
        for case in (c for c in CASES if "doc" in c):
            ids = [d["id"] for d in retriever.search(case["question"], k=len(retriever.docs))]
            ranks.append(ids.index(case["doc"]) + 1)
        ranks = np.array(ranks)
        rows.append({"método": method, "hit@1": (ranks == 1).mean(),
                     "hit@3": (ranks <= 3).mean(), "mrr": (1 / ranks).mean()})
    return pd.DataFrame(rows).round(2)


def evaluate_end_to_end(model):
    rows = []
    for case in CASES:
        gold = query(case["gold_sql"]) if "gold_sql" in case else None
        if gold is not None:
            assert not gold.empty, f"gabarito vazio: {case['question']}"
        for mode in ("sql", "rag", "hybrid"):
            sql_ok = np.nan if gold is None or mode == "rag" else 0.0
            start = time.perf_counter()
            try:
                out = ask(case["question"], mode, model)
                if not np.isnan(sql_ok):
                    sql_ok = float(first_col(out["result"]) == first_col(gold))
                ok, error = answer_ok(case, out["answer"], gold), ""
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
    args = parser.parse_args()

    REPORTS.mkdir(exist_ok=True)
    sections = ["## Retrieval (10 perguntas com documento esperado)",
                md(evaluate_retrieval().set_index("método"))]

    if args.llm:
        df = evaluate_end_to_end(args.model)
        df.to_csv(REPORTS / "evaluation.csv", index=False)
        acc = df.pivot_table(index="category", columns="mode", values="answer_ok").round(2)
        sql = df.pivot_table(index="category", columns="mode", values="sql_ok").dropna(how="all").round(2)
        sec = df.groupby("mode")["seconds"].mean().round(1).to_frame("segundos (média)")
        sections += ["## Resposta correta por categoria", md(acc),
                     "## SQL correto (execution accuracy)", md(sql),
                     "## Latência", md(sec)]

    text = "\n\n".join(sections)
    (REPORTS / "results.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
