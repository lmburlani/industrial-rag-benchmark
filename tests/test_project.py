import pandas as pd
import pytest
import ask
import evaluate
import generate_data
from db import DB_PATH, query
from retrieval import get_retriever

VALID = {str(i) for i in range(1, 13)}


@pytest.fixture(scope="session", autouse=True)
def database():
    if not DB_PATH.exists():
        generate_data.main()


def test_only_some_machines_have_anomalies():
    n = query("SELECT COUNT(DISTINCT machine_id) AS n FROM sensor_readings WHERE is_anomaly").iloc[0]["n"]
    total = query("SELECT COUNT(DISTINCT machine_id) AS n FROM sensor_readings").iloc[0]["n"]
    assert 0 < n < total


def test_sql_cannot_read_files():
    with pytest.raises(Exception):
        query("SELECT * FROM read_csv('/etc/hostname')")


def test_safe_select():
    assert ask.safe_select("```sql\nSELECT 1;\n```") == "SELECT 1"
    with pytest.raises(ValueError):
        ask.safe_select("DROP TABLE sensor_readings")
    with pytest.raises(ValueError):
        ask.safe_select("SELECT 1; SELECT 2")


def test_index_has_knowledge_and_machine_summaries():
    docs = get_retriever("tfidf").docs
    assert sum(d["id"].startswith("summary_machine_") for d in docs) == generate_data.N_MACHINES
    assert any(d["id"] == "machine_pump" for d in docs)


def test_tfidf_retrieves_expected_doc():
    docs = get_retriever("tfidf").search("Quais são as falhas típicas de bombas?", k=1)
    assert docs[0]["id"] == "machine_pump"


@pytest.mark.parametrize("mode, has_docs, has_sql", [("sql", False, True), ("rag", True, False), ("hybrid", True, True)])
def test_modes_with_fake_llm(monkeypatch, mode, has_docs, has_sql):
    def fake_generate(prompt, model=None):
        return "SELECT machine_id FROM sensor_readings GROUP BY machine_id LIMIT 3" if "DuckDB" in prompt else "ok"

    monkeypatch.setattr(ask, "generate", fake_generate)
    out = ask.ask("Qual máquina tem maior vibração?", mode, method="tfidf")
    assert bool(out["docs"]) == has_docs
    assert (out["sql"] is not None) == has_sql
    assert out["answer"] == "ok"


def test_answer_ok_checks_machine_ids():
    gold = pd.DataFrame({"machine_id": [3, 7, 11]})
    assert evaluate.answer_ok({}, "As 3 máquinas são 3, 7 e 11.", gold, VALID)
    assert not evaluate.answer_ok({}, "As 3 máquinas são 7, 5 e 11.", gold, VALID)
    assert not evaluate.answer_ok({}, "As máquinas 3, 7, 11 e 12.", gold, VALID)
    assert not evaluate.answer_ok({}, "As 3 máquinas com maior vibração.", gold, VALID)


def test_answer_ok_requires_two_keywords():
    case = {"keywords": ["rolamento", "folga", "desbalanceamento"]}
    assert evaluate.answer_ok(case, "Pode ser desgaste de rolamento ou folga.", None, VALID)
    assert not evaluate.answer_ok(case, "Pode ser rolamento.", None, VALID)
    assert evaluate.answer_ok({"keywords": ["imediata"]}, "Exige inspeção imediata.", None, VALID)


def test_gold_queries_are_not_empty():
    from cases import CASES
    for case in CASES:
        if "gold_sql" in case:
            assert not query(case["gold_sql"]).empty, case["question"]
