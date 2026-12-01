import pytest
import ask
import generate_data
from db import DB_PATH, query
from retrieval import get_retriever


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


def test_tfidf_retrieves_expected_doc():
    docs = get_retriever("tfidf").search("Quais são as falhas típicas de bombas?", k=1)
    assert docs[0]["id"] == "machine_pump"


def test_hybrid_with_fake_llm(monkeypatch):
    def fake_generate(prompt, model=None):
        return "SELECT machine_id FROM sensor_readings GROUP BY machine_id LIMIT 3" if "DuckDB" in prompt else "ok"

    monkeypatch.setattr(ask, "generate", fake_generate)
    out = ask.ask("Qual máquina tem maior vibração?", "hybrid", method="tfidf")
    assert len(out["docs"]) == 3 and len(out["result"]) == 3 and out["answer"] == "ok"
