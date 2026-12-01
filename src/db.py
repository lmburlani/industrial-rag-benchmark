from pathlib import Path
import duckdb

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "industrial.duckdb"


def query(sql):
    if not DB_PATH.exists():
        raise FileNotFoundError("Banco não encontrado. Rode: python src/generate_data.py")
    # read_only + sem acesso externo: o SQL gerado pelo LLM não escreve no banco nem lê arquivos
    with duckdb.connect(str(DB_PATH), read_only=True, config={"enable_external_access": False}) as con:
        return con.execute(sql).df()
